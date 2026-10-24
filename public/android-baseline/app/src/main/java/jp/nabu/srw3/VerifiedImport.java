package jp.nabu.srw3;

import java.io.*;
import java.nio.file.*;
import java.security.*;
import java.util.concurrent.atomic.AtomicBoolean;

/** Streaming verification before atomic publication; never truncates the old input. */
final class VerifiedImport {
    static final long DISC_BYTES = 347569213L;
    static final String DISC_SHA256 = "f5da2a09288cbc89bf639a59b478913179dea7581787d0f807bd85f739b93b97";
    interface Progress { void bytes(long n); }
    static String hex(byte[] b) {
        StringBuilder s = new StringBuilder();
        for (byte v : b) s.append(String.format(java.util.Locale.ROOT, "%02x", v & 255));
        return s.toString();
    }
    static void copy(InputStream source, File destination, long expectedSize, String expectedHash,
                     AtomicBoolean cancelled, Progress progress) throws Exception {
        try (InputStream ownedSource = source) {
        File parent = destination.getParentFile();
        if (!parent.isDirectory() && !parent.mkdirs()) throw new IOException("保存先を作成できません");
        File temporary = File.createTempFile(".import-", ".part", parent);
        try {
            MessageDigest hash = MessageDigest.getInstance("SHA-256");
            long total = 0;
            try (InputStream in = ownedSource; FileOutputStream out = new FileOutputStream(temporary)) {
                byte[] buffer = new byte[1024 * 1024];
                for (;;) {
                    if (cancelled.get()) throw new InterruptedIOException("取り込みを中止しました");
                    int n = in.read(buffer);
                    if (n < 0) break;
                    if (n == 0) continue;
                    if (n > expectedSize - total) throw new IOException("対応するCHDとサイズが異なります");
                    out.write(buffer, 0, n); hash.update(buffer, 0, n); total += n;
                    progress.bytes(total);
                }
                if (total != expectedSize || !hex(hash.digest()).equals(expectedHash))
                    throw new IOException("対応するデータと一致しません。以前のデータは変更していません");
                out.getFD().sync();
            }
            synchronized (cancelled) {
                if (cancelled.get()) throw new InterruptedIOException("取り込みを中止しました");
                // Same-directory atomic replace. No delete-then-rename fallback.
                Files.move(temporary.toPath(), destination.toPath(),
                           StandardCopyOption.ATOMIC_MOVE, StandardCopyOption.REPLACE_EXISTING);
            }
        } finally { Files.deleteIfExists(temporary.toPath()); }
        }
    }
    static boolean valid(File file, long size, String sha) throws Exception {
        if (!file.isFile() || file.length() != size) return false;
        MessageDigest digest = MessageDigest.getInstance("SHA-256");
        try (InputStream in = new FileInputStream(file)) {
            byte[] b = new byte[1024 * 1024]; int n;
            while ((n = in.read(b)) != -1) digest.update(b, 0, n);
        }
        return hex(digest.digest()).equals(sha);
    }
}
