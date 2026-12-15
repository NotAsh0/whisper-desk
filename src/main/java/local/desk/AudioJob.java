package local.desk;

import android.content.Context;
import android.net.Uri;
import com.yausername.ffmpeg.FFmpeg;
import com.yausername.youtubedl_android.YoutubeDL;
import com.yausername.youtubedl_android.YoutubeDLRequest;
import java.io.*;
import java.net.*;
import java.security.MessageDigest;
import java.util.*;
import java.util.function.Consumer;

final class AudioJob {
    static final String[] NAMES = {"Tiny", "Base", "Small", "Medium"};
    static final int[] MB = {32, 60, 190, 539};
    private static final String[] HASH = {
        "818710568da3ca15689e31a743197b520007872ff9576237bda97bd1b469c3d7",
        "422f1ae452ade6f30a004d7e5c6a43195e4433bc370bf23fac9cc591f01a8898",
        "ae85e4a935d7a567bd102fe55afc16bb595bdb618e11b2fc7591bc08120411bb",
        "19fea4b380c3a618ec4723c3eef2eb785ffba0d0538cf43f8f235e7b3b34220f"
    };
    final Context ctx;
    final Consumer<String> status;
    final File dir;
    final int index;
    volatile boolean cancelled;
    volatile Process decoder;
    volatile HttpURLConnection connection;

    AudioJob(Context ctx, int index, Consumer<String> status) {
        this.ctx = ctx;
        this.status = status;
        this.index = index;
        dir = new File(ctx.getCacheDir(), "audio-" + UUID.randomUUID());
    }

    void cancel() {
        cancelled = true;
        new Thread(() -> {
            Process proc = decoder;
            if (proc != null) proc.destroyForcibly();
            HttpURLConnection http = connection;
            if (http != null) http.disconnect();
            YoutubeDL.INSTANCE.destroyProcessById(dir.getName());
        }).start();
    }

    void check() throws InterruptedIOException {
        if (cancelled) throw new InterruptedIOException();
    }

    static String filename(int i) {
        return "ggml-" + NAMES[i].toLowerCase(Locale.ROOT) + (i == 3 ? "-q5_0.bin" : "-q5_1.bin");
    }

    File model() throws Exception {
        File dest = new File(ctx.getNoBackupFilesDir(), filename(index));
        if (dest.isFile()) return dest;
        status.accept("Connecting to model storage…");
        File part = new File(dir, "download.part");
        URL url = new URL("https://huggingface.co/ggerganov/whisper.cpp/resolve/5359861c739e955e79d9a303bcbc70fb988958b1/" + dest.getName());
        connection = (HttpURLConnection)url.openConnection();
        connection.setConnectTimeout(20000);
        connection.setReadTimeout(30000);
        MessageDigest sha = MessageDigest.getInstance("SHA-256");
        try (InputStream in = connection.getInputStream(); OutputStream out = new FileOutputStream(part)) {
            byte[] block = new byte[65536];
            int total = 0, prev = -1;
            for (int n; (n = in.read(block)) != -1;) {
                check();
                sha.update(block, 0, n);
                out.write(block, 0, n);
                total += n;
                int mb = total / 1000000;
                if (mb != prev) status.accept("Downloading " + NAMES[index] + " · " + mb + " / " + MB[index] + " MB");
                prev = mb;
            }
        } catch (IOException e) {
            throw new IOException("Download failed. Check your connection and free storage, then retry.", e);
        } finally { connection.disconnect(); }
        String digest = String.format(Locale.ROOT, "%064x", new java.math.BigInteger(1, sha.digest()));
        if (!HASH[index].equals(digest) || !part.renameTo(dest))
            throw new IOException("Could not verify or store model. Retry download.");
        return dest;
    }

    File prepare(Uri local, String link) throws Exception {
        if (!dir.mkdirs()) throw new IOException("Cannot create temporary folder.");
        File source = new File(dir, "input");
        if (local != null) {
            status.accept("Reading recording…");
            try (InputStream in = ctx.getContentResolver().openInputStream(local);
                 OutputStream out = new FileOutputStream(source)) {
                byte[] block = new byte[131072];
                for (int n; (n = in.read(block)) != -1;) {
                    check();
                    out.write(block, 0, n);
                }
            }
        } else {
            URI u = URI.create(link);
            if (!"https".equals(u.getScheme()) || !Arrays.asList("youtu.be","youtube.com","www.youtube.com","music.youtube.com","m.youtube.com").contains(u.getAuthority())
                    || !u.getPath().matches("/(watch|shorts/[a-zA-Z0-9_-]+|[a-zA-Z0-9_-]{11})"))
                throw new IOException("Paste an HTTPS YouTube video link.");
            status.accept("Downloading permitted audio…");
            YoutubeDL.INSTANCE.init(ctx);
            YoutubeDLRequest req = new YoutubeDLRequest(link);
            req.addOption("--no-playlist").addOption("--no-cache-dir").addOption("--match-filter","!is_live")
               .addOption("-f","bestaudio/best").addOption("-o",source.getPath());
            check();
            try {
                YoutubeDL.INSTANCE.execute(req, dir.getName(), (pct, eta, msg) -> {
                    if (pct >= 0) status.accept("Downloading audio · " + pct.intValue() + "%");
                    return kotlin.Unit.INSTANCE;
                });
            } catch (Exception e) {
                throw new IOException("YouTube unavailable. Check the link or choose a permitted local copy.", e);
            }
        }
        check();
        status.accept("Decoding with FFmpeg…");
        YoutubeDL.INSTANCE.init(ctx);
        FFmpeg.INSTANCE.init(ctx);
        File pcm = new File(dir, "speech.f32");
        ProcessBuilder pb = new ProcessBuilder(ctx.getApplicationInfo().nativeLibraryDir + "/libffmpeg.so",
            "-nostdin","-v","error","-protocol_whitelist","file,pipe","-i",source.getPath(),
            "-map","0:a:0","-ar","16000","-ac","1","-f","f32le",pcm.getPath());
        pb.environment().put("LD_LIBRARY_PATH",ctx.getNoBackupFilesDir() + "/youtubedl-android/packages/python/usr/lib:" +
            ctx.getNoBackupFilesDir() + "/youtubedl-android/packages/ffmpeg/usr/lib");
        pb.redirectErrorStream(true).redirectOutput(new File(dir,"decode.log"));
        decoder = pb.start();
        if (cancelled) decoder.destroyForcibly();
        if (decoder.waitFor() != 0 || pcm.length() == 0)
            throw new IOException("Could not decode audio. Check storage and the audio track.");
        return pcm;
    }

    void clean() {
        File[] files = dir.listFiles();
        if (files != null) for (File f : files) f.delete();
        dir.delete();
    }
}
