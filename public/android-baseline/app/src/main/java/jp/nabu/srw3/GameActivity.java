package jp.nabu.srw3;

import java.io.File;
import java.io.InputStream;
import java.io.OutputStream;
import java.io.FileInputStream;
import android.app.AlertDialog;
import android.content.Intent;
import android.os.Bundle;
import android.view.Gravity;
import android.view.View;
import android.widget.Button;
import android.widget.FrameLayout;
import java.util.concurrent.Executors;
import java.util.concurrent.ExecutorService;
import org.libsdl.app.SDLActivity;

/** SDL Java source is supplied by the pinned SDL build dependency, not vendored here. */
public final class GameActivity extends SDLActivity {
    private static native void nativePrepareRuntime(String absoluteAppFilesRoot);
    private File preparedRoot;
    private static final int SAVE_GAME_LOG = 12;
    private static final ExecutorService LOG_IO = Executors.newSingleThreadExecutor();
    private AlertDialog menu;
    private android.window.OnBackInvokedCallback systemBack;
    private boolean activityResumed, exportPending, leaving, destroyed;

    @Override protected void onCreate(Bundle state) {
        super.onCreate(state);
        if (preparedRoot == null) return; // Keep SDL's startup error dialog, no native actions.
        Button button = new Button(this);
        button.setText("⋮"); button.setContentDescription("メニュー");
        int size = (int)(48 * getResources().getDisplayMetrics().density);
        FrameLayout.LayoutParams layout = new FrameLayout.LayoutParams(size, size, Gravity.TOP | Gravity.RIGHT);
        button.setAlpha(0.8f); button.setOnClickListener(v -> showMenu());
        addContentView(button, layout);
        // Do not take controller focus away from the SDL surface during gameplay.
        button.setFocusable(false);
        if (android.os.Build.VERSION.SDK_INT >= 33) {
            systemBack = this::showMenu;
            getOnBackInvokedDispatcher().registerOnBackInvokedCallback(
                android.window.OnBackInvokedDispatcher.PRIORITY_DEFAULT, systemBack);
        }
    }
    @Override public boolean dispatchKeyEvent(android.view.KeyEvent event) {
        android.view.InputDevice device = event.getDevice();
        int sources = device == null ? event.getSource() : device.getSources();
        boolean pad = (sources & android.view.InputDevice.SOURCE_GAMEPAD) == android.view.InputDevice.SOURCE_GAMEPAD ||
                      (sources & android.view.InputDevice.SOURCE_JOYSTICK) == android.view.InputDevice.SOURCE_JOYSTICK;
        boolean mouse = (event.getSource() & android.view.InputDevice.SOURCE_MOUSE) == android.view.InputDevice.SOURCE_MOUSE;
        if (event.getKeyCode() == android.view.KeyEvent.KEYCODE_BACK && !pad && !mouse && preparedRoot != null) {
            if (event.getAction() == android.view.KeyEvent.ACTION_UP && !event.isCanceled()) showMenu();
            return true;
        }
        return super.dispatchKeyEvent(event);
    }
    @Override public void onBackPressed() {
        if (preparedRoot == null) { super.onBackPressed(); return; }
        showMenu();
    }
    @Override protected void onResume() {
        activityResumed = true;
        super.onResume();
    }
    @Override protected void onPause() {
        activityResumed = false;
        super.onPause();
    }
    @Override protected void resumeNativeThread() {
        if (NavigationPolicy.canResume(menu != null, exportPending, leaving, destroyed)) super.resumeNativeThread();
    }
    private void displayPaused(AlertDialog next) {
        AlertDialog previous = menu;
        menu = next;
        pauseNativeThread();
        next.setOnDismissListener(d -> {
            if (menu != next) return;
            menu = null;
            if (activityResumed && !exportPending && !leaving && !destroyed) resumeNativeThread();
        });
        if (previous != null) previous.dismiss();
        next.show();
    }
    private void showMenu() {
        if (destroyed || leaving || isFinishing() || exportPending || menu != null) return;
        boolean hasLog = new File(preparedRoot, "logs/startup.log").isFile();
        String[] choices = hasLog ? new String[]{"再開", "初期画面へ", "起動ログを保存"}
                                  : new String[]{"再開", "初期画面へ"};
        AlertDialog next = new AlertDialog.Builder(this).setItems(choices, (d, which) -> {
            if (which == 1) {
                AlertDialog confirmation = new AlertDialog.Builder(this)
                    .setMessage("ゲーム内で保存していない進行状況は失われます。初期画面へ戻りますか？")
                    .setNegativeButton("キャンセル", (c, w) -> {})
                    .setPositiveButton("戻る", (c, w) -> {
                        leaving = true;
                        // Normal SDL shutdown; no process kill and no save-file deletion.
                        finish();
                    }).create();
                displayPaused(confirmation);
            } else if (which == 2) {
                exportPending = true;
                Intent create = new Intent(Intent.ACTION_CREATE_DOCUMENT);
                create.addCategory(Intent.CATEGORY_OPENABLE); create.setType("text/plain");
                create.putExtra(Intent.EXTRA_TITLE, "SRW3-startup.log");
                try { startActivityForResult(create, SAVE_GAME_LOG); }
                catch (RuntimeException e) { exportPending = false; }
            }
        }).create();
        displayPaused(next);
    }
    @Override protected void onActivityResult(int request, int result, Intent data) {
        super.onActivityResult(request, result, data);
        if (request != SAVE_GAME_LOG) return;
        if (result != RESULT_OK || data == null || data.getData() == null ||
                !"content".equals(data.getData().getScheme())) {
            exportPending = false; showMenu(); return;
        }
        android.net.Uri destination = data.getData();
        LOG_IO.execute(() -> {
            String status;
            try (InputStream in = new FileInputStream(new File(preparedRoot, "logs/startup.log"));
                 OutputStream out = getContentResolver().openOutputStream(destination, "wt")) {
                if (out == null) throw new java.io.IOException();
                byte[] buffer = new byte[65536]; int n;
                while ((n = in.read(buffer)) != -1) out.write(buffer, 0, n);
                status = "起動ログを保存しました";
            } catch (Exception e) { status = "ログを保存できませんでした"; }
            final String message = status;
            runOnUiThread(() -> {
                exportPending = false;
                if (destroyed || leaving || isFinishing()) return;
                android.widget.Toast.makeText(this, message, android.widget.Toast.LENGTH_SHORT).show();
                showMenu();
            });
        });
    }
    private boolean isDedicatedGameProcess() {
        String expected = getPackageName() + ":game";
        if (android.os.Build.VERSION.SDK_INT >= 28)
            return expected.equals(android.app.Application.getProcessName());
        android.app.ActivityManager manager = (android.app.ActivityManager)getSystemService(ACTIVITY_SERVICE);
        if (manager == null) return false;
        try {
            java.util.List<android.app.ActivityManager.RunningAppProcessInfo> rows = manager.getRunningAppProcesses();
            if (rows == null) return false;
            for (android.app.ActivityManager.RunningAppProcessInfo row : rows)
                if (row.pid == android.os.Process.myPid() && row.uid == android.os.Process.myUid())
                    return expected.equals(row.processName);
        } catch (RuntimeException unavailable) { return false; }
        return false;
    }
    @Override protected void onDestroy() {
        destroyed = true; leaving = true;
        if (android.os.Build.VERSION.SDK_INT >= 33 && systemBack != null)
            getOnBackInvokedDispatcher().unregisterOnBackInvokedCallback(systemBack);
        if (menu != null) { AlertDialog current = menu; menu = null; current.dismiss(); }
        boolean dedicatedGame = isDedicatedGameProcess();
        super.onDestroy(); // SDL nativeSendQuit -> SDLThread join -> nativeQuit.
        // Only after synchronous SDL teardown returns, end the dedicated process.
        // Also releases a cached process after startup failure. Never kill Launcher
        // or terminate before the SDL thread joins; no killProcess/SIGKILL.
        if (dedicatedGame) System.exit(0);
    }
    @Override protected String[] getLibraries() { return new String[]{"SDL2", "main"}; }
    @Override public void loadLibraries() {
        super.loadLibraries();
        // SDLActivity.onCreate catches startup exceptions here and shows its error
        // dialog. Do not throw preparation errors on the uncaught SDLMain thread.
        try {
            File root = RuntimeFiles.root(this).getCanonicalFile();
            nativePrepareRuntime(root.getAbsolutePath());
            preparedRoot = root;
        } catch (java.io.IOException e) {
            throw new IllegalStateException("起動フォルダを確認できません", e);
        }
    }
    @Override protected String[] getArguments() {
        File root = preparedRoot;
        if (root == null) throw new IllegalStateException("Runtime was not prepared");
        return new String[]{"--game", new File(root, "game.toml").getAbsolutePath(),
            "--disc", new File(root, "gamedata/ui.chd").getAbsolutePath(),
            "--bios", new File(root, "bios/openbios.bin").getAbsolutePath(),
            "--renderer", "software", "--memcard-dir", new File(root, "saves").getAbsolutePath(),
            "--no-launcher"};
    }
}
