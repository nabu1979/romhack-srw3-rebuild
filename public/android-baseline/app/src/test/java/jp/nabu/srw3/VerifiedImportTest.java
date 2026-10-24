package jp.nabu.srw3;

import java.io.*;
import java.nio.file.*;
import java.security.MessageDigest;
import java.util.Arrays;
import java.util.concurrent.atomic.AtomicBoolean;

/** Standalone host test; no Android classes, external test framework or game data. */
public final class VerifiedImportTest {
    public static void main(String[] args) throws Exception {
        Path dir = Files.createTempDirectory("srw-import-test-");
        File target = dir.resolve("input.chd").toFile();
        byte[] old = {1,2,3}, next = {4,5,6,7};
        String hash = VerifiedImport.hex(MessageDigest.getInstance("SHA-256").digest(next));
        try {
            Files.write(target.toPath(), old);
            reject(target, old, new ByteArrayInputStream(next), 3, hash, new AtomicBoolean());
            reject(target, old, new ByteArrayInputStream(next), 5, hash, new AtomicBoolean());
            reject(target, old, new ByteArrayInputStream(next), 4, "00", new AtomicBoolean());
            reject(target, old, new ByteArrayInputStream(next), 4, hash, new AtomicBoolean(true));
            reject(target, old, new InputStream() { public int read() throws IOException { throw new IOException("provider"); } }, 4, hash, new AtomicBoolean());
            AtomicBoolean cancel = new AtomicBoolean();
            try {
                VerifiedImport.copy(new ByteArrayInputStream(next), target, 4, hash, cancel, n -> cancel.set(true));
                throw new AssertionError("cancel accepted");
            } catch (InterruptedIOException expected) { }
            if (!Arrays.equals(old, Files.readAllBytes(target.toPath()))) throw new AssertionError("old replaced");
            VerifiedImport.copy(new ByteArrayInputStream(next), target, 4, hash, new AtomicBoolean(), n -> {});
            if (!VerifiedImport.valid(target, 4, hash)) throw new AssertionError("valid import failed");
            String[] members = dir.toFile().list();
            if (members == null || members.length != 1) throw new AssertionError("temporary residue");
            System.out.println("VerifiedImport focused checks passed");
        } finally {
            try (java.util.stream.Stream<Path> paths = Files.list(dir)) {
                paths.forEach(p -> { try { Files.delete(p); } catch (IOException e) { throw new java.io.UncheckedIOException(e); } });
            }
            Files.delete(dir);
        }
    }
    static void reject(File target, byte[] old, InputStream input, long size, String hash, AtomicBoolean cancel) throws Exception {
        try {
            VerifiedImport.copy(input, target, size, hash, cancel, n -> {});
            throw new AssertionError("invalid input accepted");
        } catch (IOException expected) { }
        if (!Arrays.equals(old, Files.readAllBytes(target.toPath()))) throw new AssertionError("old input changed");
    }
}
