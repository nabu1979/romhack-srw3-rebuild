package jp.nabu.srw3;

import java.io.File;
import org.libsdl.app.SDLActivity;

/** SDL Java source is supplied by the pinned SDL build dependency, not vendored here. */
public final class GameActivity extends SDLActivity {
    private static native void nativePrepareRuntime(String absoluteAppFilesRoot);
    @Override protected String[] getLibraries() { return new String[]{"SDL2", "main"}; }
    @Override protected String[] getArguments() {
        File root = RuntimeFiles.root(this);
        // Native implementation must validate the private root, chdir and set root/env
        // before SDL_main. Failure throws and must NOT fall through to SDL_main.
        nativePrepareRuntime(root.getAbsolutePath());
        return new String[]{"--game", new File(root, "game.toml").getAbsolutePath(),
            "--disc", RuntimeFiles.disc(this).getAbsolutePath(),
            "--bios", new File(root, "bios/openbios.bin").getAbsolutePath(),
            "--renderer", "software", "--memcard-dir", new File(root, "saves").getAbsolutePath(),
            "--no-launcher"};
    }
}
