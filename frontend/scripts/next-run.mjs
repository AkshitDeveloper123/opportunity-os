import { spawn } from "node:child_process";
import { createRequire } from "node:module";
import path from "node:path";

const require = createRequire(import.meta.url);
const subcommand = process.argv[2] || "dev";
const extraArgs = process.argv.slice(3);

const env = { ...process.env };
const nextBin = require.resolve("next/dist/bin/next");

let useWebpackFallback = false;
if (subcommand === "dev" || subcommand === "build" || subcommand === "start") {
  // On hosts where native @next/swc .node binaries are blocked (e.g. Windows Application Control),
  // use the official @next/swc-wasm-nodejs package with --webpack.
  try {
    const nativePkg = `@next/swc-${process.platform}-${process.arch}-msvc`;
    if (process.platform === "win32") {
      require(nativePkg);
    }
  } catch {
    useWebpackFallback = subcommand !== "start";
    const wasmDir = path.dirname(require.resolve("@next/swc-wasm-nodejs/package.json"));
    if (!env.NEXT_TEST_WASM_DIR) {
      env.NEXT_TEST_WASM_DIR = wasmDir;
    }
  }
}

const args = [nextBin, subcommand];
if (useWebpackFallback && !extraArgs.includes("--webpack") && !extraArgs.includes("--turbopack")) {
  args.push("--webpack");
}
args.push(...extraArgs);

const child = spawn(process.execPath, args, { stdio: "inherit", env });
child.on("exit", (code) => {
  process.exit(code ?? 0);
});
