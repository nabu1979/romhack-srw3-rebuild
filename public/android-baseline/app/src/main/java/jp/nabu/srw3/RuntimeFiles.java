package jp.nabu.srw3;

import android.content.Context;
import java.io.*;
import java.util.HashSet;
import java.util.Set;
import java.util.concurrent.atomic.AtomicBoolean;

/** Only build-manifest-listed immutable companions; never restores or replaces saves/settings. */
final class RuntimeFiles {
    static File root(Context c) { return new File(c.getFilesDir(), "runtime"); }
    static File disc(Context c) { return new File(root(c), "gamedata/ui.chd"); }
    static void prepare(Context c, AtomicBoolean cancel) throws Exception {
        File root = root(c);
        for (String dir : new String[]{"saves", "cache", "logs", "gamedata"}) {
            File d = new File(root, dir);
            if (!d.isDirectory() && !d.mkdirs()) throw new IOException("保存先を作成できません");
        }
        Set<String> seen = new HashSet<>();
        try (BufferedReader reader = new BufferedReader(new InputStreamReader(
                c.getAssets().open("runtime/companions.tsv"), java.nio.charset.StandardCharsets.UTF_8))) {
            String line;
            while ((line = reader.readLine()) != null) {
                if (line.isEmpty() || line.startsWith("#")) continue;
                String[] p = line.split("\t", -1);
                if (p.length != 3 || !p[0].matches("[0-9a-f]{64}") ||
                    !p[1].matches("[0-9]+") || !allowed(p[2]) || !seen.add(p[2]))
                    throw new IOException("同梱ファイル一覧が不正です");
                long size = Long.parseLong(p[1]);
                if (size <= 0 || size > 64L * 1024 * 1024) throw new IOException("同梱サイズが不正です");
                File dest = new File(root, p[2]);
                if (!dest.getCanonicalPath().startsWith(root.getCanonicalPath() + File.separator))
                    throw new IOException("同梱保存先が不正です");
                if (dest.exists()) {
                    if (!VerifiedImport.valid(dest, size, p[0]))
                        throw new IOException("既存の同梱ファイルが異なります。保存データは変更していません");
                } else {
                    VerifiedImport.copy(c.getAssets().open("runtime/" + p[2]), dest, size,
                                        p[0], cancel, n -> {});
                }
            }
        }
        if (!seen.contains("game.toml") || !seen.contains("bios/openbios.bin"))
            throw new IOException("必要な同梱ファイルがありません");
    }
    private static boolean allowed(String p) {
        if (p.startsWith("/") || p.contains("..") || p.contains("\\") || !p.matches("[A-Za-z0-9_./-]+")) return false;
        return p.equals("game.toml") || p.equals("libmain.so.execution.json") ||
               p.startsWith("bios/") || p.startsWith("assets/") ||
               p.startsWith("psx_execution/") || p.startsWith("licenses/");
    }
}
