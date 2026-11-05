package de.rhodiumgermany.mamamobile;

import java.nio.file.FileAlreadyExistsException;
import java.nio.file.Files;
import java.nio.file.Path;
import java.security.MessageDigest;
import java.util.Arrays;
import java.util.HexFormat;

public final class OwnerArchiveExportFixture {
    public static void main(String[] args) throws Exception {
        Path input = Path.of(args[0]);
        Path work = Path.of(args[1]);
        Path state = work.resolve("source");
        char[] phrase = "FIXTURE-ONLY-not-an-owner-key".toCharArray();
        try {
            OwnerArchiveRestore.restore(input.resolve("state.rhsa"), state, phrase);
            byte[] expected = Files.readAllBytes(state.resolve("active-state.bin"));
            Path first = work.resolve("one.rhsa");
            Path second = work.resolve("two.rhsa");
            OwnerArchiveExport.export(state, first, phrase);
            OwnerArchiveExport.export(state, second, phrase);
            byte[] firstBytes = Files.readAllBytes(first);
            if (Arrays.equals(firstBytes, Files.readAllBytes(second))) throw new AssertionError("IDENTICAL_CIPHERTEXT");
            try {
                OwnerArchiveExport.export(state, first, phrase);
                throw new AssertionError("OVERWRITE_ACCEPTED");
            } catch (FileAlreadyExistsException correct) {
                if (!Arrays.equals(firstBytes, Files.readAllBytes(first))) throw new AssertionError("ARCHIVE_CHANGED");
            }
            for (Path archive : new Path[]{first, second}) {
                Path restored = work.resolve(archive.getFileName() + "-restored");
                var snapshot = OwnerArchiveRestore.restore(archive, restored, phrase);
                if (!Arrays.equals(snapshot.chatBytes(), Files.readAllBytes(input.resolve("chat.bin")))
                        || !Arrays.equals(snapshot.knowledgeBytes(), Files.readAllBytes(input.resolve("knowledge.bin")))
                        || !Arrays.equals(expected, Files.readAllBytes(restored.resolve("active-state.bin")))) {
                    throw new AssertionError("RESTORE_MISMATCH");
                }
            }
            if (!Arrays.equals(expected, Files.readAllBytes(state.resolve("active-state.bin")))) {
                throw new AssertionError("SOURCE_CHANGED");
            }
            System.out.println("PASS two export/restore cycles, equal payloads, overwrite rejected");
            System.out.println("STATE_SHA256=" + HexFormat.of().formatHex(MessageDigest.getInstance("SHA-256").digest(expected)));
        } finally {
            Arrays.fill(phrase, (char) 0);
        }
    }
}
