#include <jni.h>
#include <whisper.h>
#include <atomic>
#include <cstring>
#include <fcntl.h>
#include <sys/mman.h>
#include <unistd.h>

static std::atomic<bool> cancelled{false};
static std::atomic<int> percent{0};

extern "C" JNIEXPORT void JNICALL Java_local_desk_Main_stop(JNIEnv*, jclass, jboolean value) {
    cancelled = value;
    if (!value) percent = 0;
}
extern "C" JNIEXPORT jint JNICALL Java_local_desk_Main_progress(JNIEnv*, jclass) {
    return percent;
}

extern "C" JNIEXPORT jstring JNICALL Java_local_desk_Main_infer(
        JNIEnv* env, jobject self, jstring model, jstring pcm) {
    const char* path = env->GetStringUTFChars(pcm, nullptr);
    int fd = open(path, O_RDONLY);
    env->ReleaseStringUTFChars(pcm, path);
    if (fd < 0) return nullptr;
    auto bytes = lseek(fd, 0, SEEK_END);
    void* audio = mmap(nullptr, bytes, PROT_READ, MAP_PRIVATE, fd, 0);
    close(fd);
    if (audio == MAP_FAILED) return nullptr;

    auto cfg = whisper_context_default_params();
    cfg.use_gpu = false;
    path = env->GetStringUTFChars(model, nullptr);
    auto ctx = whisper_init_from_file_with_params(path, cfg);
    env->ReleaseStringUTFChars(model, path);
    jstring language = nullptr;
    if (ctx) {
        auto p = whisper_full_default_params(WHISPER_SAMPLING_GREEDY);
        p.language = "auto";
        p.n_threads = 4;
        p.print_progress = p.print_realtime = p.print_timestamps = false;
        p.abort_callback = [](void*) { return cancelled.load(); };
        p.progress_callback = [](whisper_context*, whisper_state*, int n, void*) { percent = n; };
        if (!cancelled && whisper_full(ctx, p, static_cast<float*>(audio), bytes/sizeof(float)) == 0 && !cancelled) {
            language = env->NewStringUTF(whisper_lang_str(whisper_full_lang_id(ctx)));
            auto add = env->GetMethodID(env->GetObjectClass(self), "segment", "(JJ[B)V");
            for (int i=0; i<whisper_full_n_segments(ctx); ++i) {
                const char* text = whisper_full_get_segment_text(ctx,i);
                auto buf = env->NewByteArray(strlen(text));
                env->SetByteArrayRegion(buf, 0, strlen(text), reinterpret_cast<const jbyte*>(text));
                env->CallVoidMethod(self, add, (jlong)whisper_full_get_segment_t0(ctx,i)*10,
                                    (jlong)whisper_full_get_segment_t1(ctx,i)*10, buf);
                env->DeleteLocalRef(buf);
                if (env->ExceptionCheck()) break;
            }
        }
        whisper_free(ctx);
    }
    munmap(audio, bytes);
    return language;
}
