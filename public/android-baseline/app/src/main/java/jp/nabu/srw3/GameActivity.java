package jp.nabu.srw3;

import java.io.File;
import org.libsdl.app.SDLActivity;

/** SDL Java source is supplied by the pinned SDL build dependency, not vendored here. */
public final class GameActivity extends SDLActivity {
    private static native void nativePrepareRuntime(String absoluteAppFilesRoot);
    private File preparedRoot;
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
