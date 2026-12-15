package local.desk;

import android.app.*;
import android.content.*;
import android.database.Cursor;
import android.graphics.*;
import android.graphics.drawable.GradientDrawable;
import android.net.Uri;
import android.os.*;
import android.provider.OpenableColumns;
import android.text.*;
import android.view.*;
import android.widget.*;
import org.json.*;
import java.io.*;
import java.nio.charset.StandardCharsets;
import java.util.*;

public class Main extends Activity {
    static { System.loadLibrary("desk"); }
    private static native void stop(boolean value);
    private static native int progress();
    private native String infer(String model, String audio);

    static final int INK=0xff242326, PANEL=0xff39383d, PAPER=0xfffcfaf6,
        PEACH=0xffffb68b, LIGHT=0xffd1cac6, MUTED=0xff6b645e;
    final Handler ui = new Handler(Looper.getMainLooper());
    final Button[] models = new Button[4];
    final ArrayList<long[]> cues = new ArrayList<>();
    final ArrayList<String> words = new ArrayList<>();
    List<long[]> timings;
    AudioJob job;
    EditText url, editor;
    Button local, youtube, browse, action, export;
    TextView status, hint, metadata, empty;
    ProgressBar bar;
    ScrollView scroll;
    LinearLayout content, rail;
    Uri file;
    int selected = 2;
    boolean online, dirty;
    String language, model, pending;
    float seconds;

    int dp(int v) { return Math.round(v*getResources().getDisplayMetrics().density); }
    GradientDrawable bg(int color, int radius) {
        GradientDrawable d = new GradientDrawable();
        d.setColor(color);
        d.setCornerRadius(dp(radius));
        return d;
    }
    LinearLayout group(LinearLayout parent, boolean horizontal, int top) {
        LinearLayout l = new LinearLayout(this);
        l.setOrientation(horizontal ? LinearLayout.HORIZONTAL : LinearLayout.VERTICAL);
        if (parent != null) add(parent,l,top);
        return l;
    }
    void add(LinearLayout p, View v, int top) {
        boolean row = p.getOrientation()==LinearLayout.HORIZONTAL;
        LinearLayout.LayoutParams lp = new LinearLayout.LayoutParams(row?0:-1,-2,row?1:0);
        lp.topMargin=dp(top);
        if (row && p.getChildCount()>0) lp.leftMargin=dp(5);
        p.addView(v,lp);
    }
    TextView text(LinearLayout parent,String s,int size,int color,int top) {
        TextView t = new TextView(this);
        t.setText(s); t.setTextColor(color); t.setTextSize(size);
        add(parent,t,top);
        return t;
    }
    void style(Button b, int color, int fg) {
        b.setBackground(new android.graphics.drawable.RippleDrawable(
            android.content.res.ColorStateList.valueOf(0x44777777),bg(color,12),null));
        b.setTextColor(fg);
    }
    Button button(LinearLayout parent,String s,int top,Runnable run) {
        Button b = new Button(this);
        b.setAllCaps(false); b.setText(s); b.setTextSize(14); b.setMinHeight(dp(48));
        b.setPadding(dp(4),dp(6),dp(4),dp(6));
        b.setStateListAnimator(null);
        style(b,PANEL,PAPER);
        b.setOnClickListener(v -> run.run());
        add(parent,b,top);
        return b;
    }
    EditText field(LinearLayout parent,String placeholder) {
        EditText e = new EditText(this);
        e.setHint(placeholder); e.setTextColor(INK); e.setHintTextColor(MUTED);
        e.setBackground(bg(PAPER,12)); e.setPadding(dp(12),dp(12),dp(12),dp(12));
        e.setTextSize(16); e.setSaveEnabled(false);
        e.setImeOptions(android.view.inputmethod.EditorInfo.IME_FLAG_NO_PERSONALIZED_LEARNING);
        add(parent,e,12);
        return e;
    }

    @Override public void onCreate(Bundle saved) {
        super.onCreate(saved);
        if (Build.VERSION.SDK_INT >= 33) setRecentsScreenshotEnabled(false);
        else getWindow().addFlags(WindowManager.LayoutParams.FLAG_SECURE);
        scroll = new ScrollView(this);
        scroll.setBackgroundColor(INK);
        scroll.setFillViewport(true);
        scroll.setOnApplyWindowInsetsListener((v,w) -> {
            v.setPadding(w.getSystemWindowInsetLeft(),w.getSystemWindowInsetTop(),
                w.getSystemWindowInsetRight(),w.getSystemWindowInsetBottom());
            return w.consumeSystemWindowInsets();
        });
        content = group(null,false,0);
        content.setBackgroundColor(PAPER);
        scroll.addView(content);
        rail = group(content,false,0);
        rail.setBackgroundColor(INK);
        rail.setPadding(dp(20),dp(22),dp(20),dp(22));
        TextView name=text(rail,"Whisper Desk",25,PAPER,0);
        name.setTypeface(Typeface.create("sans-serif-medium",0));
        name.setCompoundDrawablesWithIntrinsicBounds(R.drawable.icon,0,0,0);
        name.setCompoundDrawablePadding(dp(4));
        name.setGravity(Gravity.CENTER_VERTICAL);
        LinearLayout tabs=group(rail,true,20);
        local=button(tabs,"Local file",0,()->mode(false));
        youtube=button(tabs,"YouTube",0,()->mode(true));
        browse=button(rail,"Choose audio or video…",12,this::pick);
        browse.setMaxLines(2); browse.setEllipsize(TextUtils.TruncateAt.MIDDLE);
        url=field(rail,"Paste a permitted video URL");
        url.setSingleLine(true);
        url.setInputType(InputType.TYPE_CLASS_TEXT|InputType.TYPE_TEXT_VARIATION_URI);
        text(rail,"WHISPER MODEL",12,LIGHT,22).setLetterSpacing(.1f);
        LinearLayout choices=group(rail,true,9);
        for (int i=0;i<4;i++) {
            final int n=i;
            models[i]=button(choices,AudioJob.NAMES[i],0,()->select(n));
        }
        hint=text(rail,"",13,LIGHT,10);
        action=button(rail,"Transcribe",20,this::start);
        action.setTextSize(17);
        style(action,PEACH,INK);
        bar=new ProgressBar(this,null,android.R.attr.progressBarStyleHorizontal);
        bar.setProgressTintList(android.content.res.ColorStateList.valueOf(PEACH));
        bar.setIndeterminateTintList(android.content.res.ColorStateList.valueOf(PEACH));
        bar.setProgressBackgroundTintList(android.content.res.ColorStateList.valueOf(PANEL));
        add(rail,bar,12); bar.setVisibility(View.GONE);
        status=text(rail,"On-device processing · Auto language",14,LIGHT,12);
        LinearLayout page=group(content,false,0);
        page.setPadding(dp(20),dp(19),dp(20),dp(36));
        LinearLayout head=group(page,true,0);
        text(head,"Transcript",22,INK,8).setTypeface(Typeface.DEFAULT_BOLD);
        export=button(head,"Export…",0,this::chooseFormat);
        export.setEnabled(false); export.setAlpha(.45f);
        metadata=text(page,"",13,MUTED,8);
        empty=text(page,"Choose a recording to get started.\nYour editable transcript will appear here.",16,MUTED,22);
        empty.setGravity(Gravity.CENTER); empty.setLineSpacing(dp(4),1);
        editor=field(page,"Transcript");
        editor.setPadding(0,dp(8),0,dp(8));
        editor.setInputType(InputType.TYPE_CLASS_TEXT|InputType.TYPE_TEXT_FLAG_MULTI_LINE);
        editor.setLineSpacing(dp(6),1);
        editor.setVisibility(View.GONE);
        editor.addTextChangedListener(new TextWatcher() {
            public void onTextChanged(CharSequence s,int a,int b,int c){ dirty=true; }
            public void beforeTextChanged(CharSequence s,int a,int b,int c){}
            public void afterTextChanged(Editable s){}
        });
        mode(false); select(selected);
        setContentView(scroll);
    }

    void mode(boolean web) {
        online=web;
        style(local,web?PANEL:PAPER,web?PAPER:INK);
        style(youtube,web?PAPER:PANEL,web?INK:PAPER);
        browse.setVisibility(web?View.GONE:View.VISIBLE);
        url.setVisibility(web?View.VISIBLE:View.GONE);
        status.setText(web?"Only download videos you have permission to use.":"On-device processing · Auto language");
    }
    void select(int index) {
        selected=index;
        for (int i=0;i<4;i++) style(models[i],i==index?0xff844328:PANEL,PAPER);
        boolean cached=new File(getNoBackupFilesDir(),AudioJob.filename(index)).isFile();
        hint.setText("CPU · Q5   /   "+(cached?"Ready offline":AudioJob.MB[index]+" MB on first use"));
    }
    void pick() {
        startActivityForResult(new Intent(Intent.ACTION_OPEN_DOCUMENT).setType("*/*")
            .addCategory(Intent.CATEGORY_OPENABLE).putExtra(Intent.EXTRA_MIME_TYPES,
            new String[]{"audio/*","video/*"}).putExtra(Intent.EXTRA_LOCAL_ONLY,true),1);
    }
    void busy(boolean active) {
        for (View v:new View[]{browse,url,youtube,local,editor,models[0],models[1],models[2],models[3]})
            v.setEnabled(!active);
        bar.setVisibility(active?View.VISIBLE:View.GONE);
        bar.setIndeterminate(active);
        action.setText(active?"Cancel":"Transcribe");
        action.setEnabled(true);
        export.setEnabled(!active && timings!=null);
        export.setAlpha(export.isEnabled()?1f:.45f);
        if (active) getWindow().addFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON);
        else getWindow().clearFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON);
    }
    void start() {
        if (job!=null) {
            stop(true); job.cancel(); action.setEnabled(false); status.setText("Cancelling…");
            return;
        }
        if (online?url.length()==0:file==null) {
            status.setText(online?"Paste a YouTube link first.":"Choose a recording first."); return;
        }
        if (dirty) new AlertDialog.Builder(this).setTitle("Replace unsaved transcript?")
            .setMessage("Your current text will be replaced only on success.")
            .setNegativeButton("Keep editing",null).setPositiveButton("Transcribe",(d,i)->runJob()).show();
        else runJob();
    }
    void runJob() {
        Uri source=online?null:file;
        String link=url.getText().toString().trim();
        stop(false); busy(true);
        cues.clear(); words.clear();
        AudioJob task=new AudioJob(this,selected,msg->ui.post(()->status.setText(msg)));
        job=task;
        new Thread(()->{
            try {
                File pcm=task.prepare(source,link);
                task.check();
                File weights=task.model();
                task.check();
                long started=SystemClock.elapsedRealtime();
                ui.post(()->tick(task,started));
                String lang=infer(weights.getPath(),pcm.getPath());
                task.check();
                if (lang==null || words.isEmpty()) throw new IOException("No transcript. Try clearer speech or a smaller model.");
                float duration=pcm.length()/64000f;
                ui.post(()->{
                    if (task.cancelled) return;
                    language=lang; seconds=duration; model=AudioJob.NAMES[selected];
                    timings=new ArrayList<>(cues);
                    empty.setVisibility(View.GONE);
                    editor.setVisibility(View.VISIBLE);
                    editor.setText(String.join("\n",words));
                    metadata.setText(lang.toUpperCase(Locale.ROOT)+"  /  "+model+"  /  "+words.size()+" cues · Edit one line per cue");
                    status.setText("Transcript ready · "+stamp((long)(seconds*1000)).substring(0,8));
                    scroll.post(()->scroll.smoothScrollTo(0,rail.getHeight()));
                });
            } catch (Exception e) {
                ui.post(()->status.setText(e instanceof IOException && e.getMessage()!=null ?
                    e.getMessage():"Could not process this source. Check access and try again."));
            } finally {
                task.clean();
                ui.post(()->{
                    if (task.cancelled) status.setText("Cancelled · Your previous transcript is unchanged.");
                    job=null; busy(false); select(selected);
                });
            }
        },"transcribe").start();
    }
    void tick(AudioJob task,long started) {
        if (job!=task || task.cancelled) return;
        int pct=progress();
        long elapsed=(SystemClock.elapsedRealtime()-started)/1000;
        status.setText(pct>0?"Transcribing · "+pct+"%":"Processing speech on device · "+elapsed+" s");
        if (pct>0) { bar.setIndeterminate(false); bar.setProgress(pct); }
        ui.postDelayed(()->tick(task,started),1000);
    }
    void segment(long a,long b,byte[] bytes) {
        String line=new String(bytes,StandardCharsets.UTF_8).replace('\n',' ').trim();
        if (!line.isEmpty()) { cues.add(new long[]{a,b}); words.add(line); }
    }

    String stamp(long t) {
        return String.format(Locale.ROOT,"%02d:%02d:%02d,%03d",t/3600000,t/60000%60,t/1000%60,t%1000);
    }
    String format(int i) throws JSONException {
        String value=editor.getText().toString();
        if (value.trim().isEmpty()) throw new IllegalArgumentException("Transcript is empty.");
        if (i==0) return value+"\n";
        if (i==1) return "# Transcript\n\n"+value.replace("\n","\n\n")+"\n";
        String[] lines=value.split("\n",-1);
        if (lines.length!=timings.size()) throw new IllegalArgumentException("Keep one line per cue, or export TXT or Markdown.");
        StringBuilder srt=new StringBuilder();
        JSONArray rows=new JSONArray();
        for (int n=0;n<lines.length;n++) {
            if (lines[n].trim().isEmpty()) continue;
            long[] t=timings.get(n);
            rows.put(new JSONObject().put("start",t[0]/1000.).put("end",t[1]/1000.).put("text",lines[n]));
            srt.append(rows.length()).append("\n").append(stamp(t[0])).append(" --> ")
                .append(stamp(t[1])).append("\n").append(lines[n]).append("\n\n");
        }
        return i==2?srt.toString():new JSONObject().put("language",language).put("duration",seconds)
            .put("model",model).put("segments",rows).toString(2);
    }
    void chooseFormat() {
        new AlertDialog.Builder(this).setTitle("Export transcript")
            .setItems(new String[]{"Plain text (.txt)","Markdown (.md)","Subtitles (.srt)","JSON (.json)"},(d,i)->{
                try {
                    pending=format(i);
                    String ext=new String[]{"txt","md","srt","json"}[i];
                    startActivityForResult(new Intent(Intent.ACTION_CREATE_DOCUMENT).setType(new String[]{"text/plain","text/markdown","application/x-subrip","application/json"}[i])
                        .putExtra(Intent.EXTRA_LOCAL_ONLY,true).putExtra(Intent.EXTRA_TITLE,"Transcript."+ext)
                        .addCategory(Intent.CATEGORY_OPENABLE),2);
                } catch (Exception e) { toast(e.getMessage()); }
            }).show();
    }
    void toast(String s) { Toast.makeText(this,s,Toast.LENGTH_LONG).show(); }
    @Override protected void onActivityResult(int request,int result,Intent data) {
        super.onActivityResult(request,result,data);
        if (result!=RESULT_OK || data==null || data.getData()==null) return;
        Uri uri=data.getData();
        if (request==1) {
            file=uri; browse.setText("Recording selected");
            try (Cursor c=getContentResolver().query(uri,new String[]{OpenableColumns.DISPLAY_NAME},null,null,null)) {
                if (c!=null && c.moveToFirst()) browse.setText(c.getString(0));
            }
            status.setText("Ready · Language detected automatically");
        } else if (request==2 && pending!=null) {
            try (OutputStream out=getContentResolver().openOutputStream(uri,"wt")) {
                out.write(pending.getBytes(StandardCharsets.UTF_8));
            } catch (Exception e) { toast("Save failed. Choose another folder."); return; }
            dirty=false; pending=null; toast("Transcript saved");
        }
    }
    @Override public void onBackPressed() {
        if (dirty || job!=null) new AlertDialog.Builder(this).setTitle("Leave Whisper Desk?")
            .setMessage("Any running job and unsaved transcript will be lost.")
            .setPositiveButton("Leave",(d,i)->finish()).setNegativeButton("Stay",null).show();
        else finish();
    }
    @Override protected void onDestroy() {
        if (job!=null) { stop(true); job.cancel(); }
        super.onDestroy();
    }
}
