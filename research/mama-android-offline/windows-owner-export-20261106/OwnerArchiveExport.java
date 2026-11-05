package de.rhodiumgermany.mamamobile;

import java.io.Console;
import java.io.IOException;
import java.nio.ByteBuffer;
import java.nio.channels.FileChannel;
import java.nio.file.Files;
import java.nio.file.Path;
import java.nio.file.StandardOpenOption;
import java.util.Arrays;

public final class OwnerArchiveExport {
    public static void main(String[] args) {
        Console console = System.console();
        if (args.length != 2 || console == null) {
            System.err.println("Use a local console: OwnerArchiveExport STATE_DIRECTORY NEW_ARCHIVE");
            System.exit(2);
            return;
        }
        char[] phrase = console.readPassword("New recovery phrase: ");
        char[] confirmation = null;
        int exit = 0;
        try {
            if (phrase == null) throw new IOException("CANCELLED");
            confirmation = console.readPassword("Repeat recovery phrase: ");
            if (!Arrays.equals(phrase, confirmation)) throw new IOException("PHRASES_DIFFER");
            export(Path.of(args[0]), Path.of(args[1]), phrase);
            System.out.println("ARCHIVE_VERIFIED");
        } catch (IOException | IllegalArgumentException failure) {
            System.err.println("EXPORT_FAILED. Check the state, phrase and unused archive path.");
            exit = 1;
        } finally {
            if (phrase != null) Arrays.fill(phrase, (char) 0);
            if (confirmation != null) Arrays.fill(confirmation, (char) 0);
        }
        if (exit != 0) System.exit(exit);
    }

    static void export(Path state, Path output, char[] phrase) throws IOException {
        Path target = output.toAbsolutePath().normalize();
        byte[] archive = new AtomicUserStateRepository(state).exportArchive(phrase);
        Path staging = Files.createTempFile(target.getParent(), ".rhstate-export-", ".tmp");
        try {
            try (FileChannel channel = FileChannel.open(staging, StandardOpenOption.WRITE)) {
                ByteBuffer buffer = ByteBuffer.wrap(archive);
                while (buffer.hasRemaining()) channel.write(buffer);
                channel.force(true);
            }
            if (!Arrays.equals(archive, Files.readAllBytes(staging))) {
                throw new IOException("ARCHIVE_READBACK_MISMATCH");
            }
            // Publish the verified file in one operation and refuse an existing target.
            Files.createLink(target, staging);
        } finally {
            Files.deleteIfExists(staging);
        }
    }
}
