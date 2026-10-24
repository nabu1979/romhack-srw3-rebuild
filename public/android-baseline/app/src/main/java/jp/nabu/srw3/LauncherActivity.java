package jp.nabu.srw3;

import android.app.Activity;
import android.content.Intent;
import android.net.Uri;
import android.os.Bundle;
import android.view.Gravity;
import android.widget.*;
import java.io.*;
import java.util.concurrent.*;
import java.util.concurrent.atomic.AtomicBoolean;

public final class LauncherActivity extends Activity {
    private static final int PICK_DISC = 10;
    // Serial across Activity recreation; an old import cannot race a new launch/import.
    private static final ExecutorService IO = Executors.newSingleThreadExecutor();
    private final AtomicBoolean cancel = new AtomicBoolean();
    private Button play, choose, stop;
    private TextView status;
    private ProgressBar progress;
    private boolean busy, ready, destroyed;
    @Override public void onCreate(Bundle state) {
        super.onCreate(state);
        LinearLayout layout = new LinearLayout(this);
        layout.setOrientation(LinearLayout.VERTICAL); layout.setGravity(Gravity.CENTER);
        int padding = (int)(24 * getResources().getDisplayMetrics().density);
        layout.setPadding(padding, padding, padding, padding);
        status = new TextView(this); status.setGravity(Gravity.CENTER);
        play = new Button(this); play.setText("プレイ");
        choose = new Button(this); choose.setText("CHDを選ぶ");
        stop = new Button(this); stop.setText("中止");
        progress = new ProgressBar(this, null, android.R.attr.progressBarStyleHorizontal);
        progress.setMax(100);
        layout.addView(play); layout.addView(choose); layout.addView(progress);
        layout.addView(stop); layout.addView(status); setContentView(layout);
        play.setOnClickListener(v -> check(true));
        choose.setOnClickListener(v -> {
            if (busy) return;
            Intent intent = new Intent(Intent.ACTION_OPEN_DOCUMENT);
            intent.addCategory(Intent.CATEGORY_OPENABLE); intent.setType("*/*");
            intent.addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION);
            startActivityForResult(intent, PICK_DISC);
        });
        stop.setOnClickListener(v -> cancelWork());
        check(false);
    }
    private void controls(boolean running) {
        busy = running; choose.setEnabled(!running); play.setEnabled(!running && ready);
        stop.setVisibility(running ? android.view.View.VISIBLE : android.view.View.GONE);
        progress.setVisibility(running ? android.view.View.VISIBLE : android.view.View.GONE);
    }
    private void cancelWork() {
        synchronized (cancel) { cancel.set(true); }
        status.setText("中止しています…"); stop.setEnabled(false);
    }
    private void work(Checked action) {
        if (busy) return;
        cancel.set(false); stop.setEnabled(true); controls(true);
        IO.execute(() -> {
            String error = null;
            try { action.run(); } catch (Exception e) {
                error = e instanceof InterruptedIOException ? "中止しました" : e.getMessage();
                if (error == null) error = "処理を完了できませんでした";
            }
            final String message = error;
            runOnUiThread(() -> {
                if (destroyed) return;
                controls(false);
                if (message != null) status.setText(message);
            });
        });
    }
    private void check(boolean launch) {
        status.setText("確認しています…"); progress.setIndeterminate(true);
        work(() -> {
            RuntimeFiles.prepare(getApplicationContext(), cancel);
            boolean valid = VerifiedImport.valid(RuntimeFiles.disc(this), VerifiedImport.DISC_BYTES, VerifiedImport.DISC_SHA256);
            if (cancel.get()) throw new InterruptedIOException();
            runOnUiThread(() -> {
                if (destroyed || cancel.get()) return;
                ready = valid;
                status.setText(valid ? "" : "対応するCHDを選んでください");
                if (launch && valid) startActivity(new Intent(this, GameActivity.class));
            });
        });
    }
    @Override protected void onActivityResult(int request, int result, Intent data) {
        super.onActivityResult(request, result, data);
        if (request != PICK_DISC || result != RESULT_OK || data == null || data.getData() == null) return;
        final Uri uri = data.getData();
        if (!"content".equals(uri.getScheme())) { status.setText("ファイル提供元を選び直してください"); return; }
        status.setText("取り込み中…"); progress.setIndeterminate(false); progress.setProgress(0);
        work(() -> {
            InputStream stream = getContentResolver().openInputStream(uri);
            if (stream == null) throw new IOException("選んだファイルを開けません");
            final int[] last = {-1};
            VerifiedImport.copy(stream, RuntimeFiles.disc(this), VerifiedImport.DISC_BYTES,
                    VerifiedImport.DISC_SHA256, cancel, count -> {
                        int percent = (int)(count * 100 / VerifiedImport.DISC_BYTES);
                        if (percent != last[0]) {
                            last[0] = percent;
                            runOnUiThread(() -> { if (!destroyed) progress.setProgress(percent); });
                        }
                    });
            runOnUiThread(() -> { if (!destroyed) { ready = true; status.setText(""); } });
        });
    }
    @Override public void onBackPressed() {
        if (busy) cancelWork(); else super.onBackPressed();
    }
    @Override protected void onDestroy() {
        destroyed = true;
        synchronized (cancel) { cancel.set(true); }
        super.onDestroy();
    }
    interface Checked { void run() throws Exception; }
}
