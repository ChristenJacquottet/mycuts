import { mkdir, mkdtemp, writeFile } from "node:fs/promises";
import { tmpdir } from "node:os";
import { dirname, join } from "node:path";
import { repositoryContract } from "@mycuts/repository-contract-tests";
import { LocalRepository } from "../src/index.ts";

repositoryContract("local filesystem", async () => {
  const root = await mkdtemp(join(tmpdir(), "mycuts-contract-"));
  return {
    repository: new LocalRepository(root),
    writeStaged: async (staged, file, bytes) => {
      await mkdir(dirname(join(staged, file)), { recursive: true });
      await writeFile(join(staged, file), bytes);
    },
  };
});
