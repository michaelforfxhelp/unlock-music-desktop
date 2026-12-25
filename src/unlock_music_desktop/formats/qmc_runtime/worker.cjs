const fs = require("fs");
const crypto = require("crypto");
const QmcFactory = require(process.env.QMC_BUNDLE);

async function main() {
  const QmcModule = await QmcFactory();
  const runtime = await QmcModule.ready;
  if (!runtime) throw new Error("QMC WASM module failed to initialize");

  process.stdin.setEncoding("utf8");
  let input = "";
  process.stdin.on("data", (chunk) => { input += chunk; });
  process.stdin.on("end", () => {
    try {
      const request = JSON.parse(input);
      if (request.command !== "decode") throw new Error("unsupported command");

      const source = fs.readFileSync(request.source);
      const ext = "." + String(request.ext || "").toLowerCase();
      const bufferSize = 2 * 1024 * 1024;
      const ptr = runtime._malloc(bufferSize);
      const decrypted = [];
      let tailSize = -1;
      let songId = "0";

      try {
        const prefixSize = Math.min(bufferSize, source.length);
        runtime.writeArrayToMemory(source.subarray(source.length - prefixSize), ptr);
        tailSize = runtime.preDec(ptr, prefixSize, ext);
        if (tailSize === -1) throw new Error(runtime.getErr() || "QMC preDec failed");
        songId = String(runtime.getSongId() || "0");

        let offset = 0;
        let remaining = source.length - tailSize;
        while (remaining > 0) {
          const blockSize = Math.min(remaining, bufferSize);
          const block = source.subarray(offset, offset + blockSize);
          runtime.writeArrayToMemory(block, ptr);
          const written = runtime.decBlob(ptr, blockSize, offset);
          decrypted.push(Buffer.from(runtime.HEAPU8.slice(ptr, ptr + written)));
          offset += blockSize;
          remaining -= blockSize;
        }
      } finally {
        runtime._free(ptr);
      }

      const output = Buffer.concat(decrypted);
      fs.writeFileSync(request.output, output);
      process.stdout.write(JSON.stringify({ success: true, size: output.length, tailSize, songId, sha256: crypto.createHash("sha256").update(output).digest("hex") }));
    } catch (error) {
      process.stdout.write(JSON.stringify({ success: false, error: error && error.message ? error.message : String(error) }));
    }
  });
}

main().catch((error) => {
  process.stdout.write(JSON.stringify({ success: false, error: error && error.message ? error.message : String(error) }));
});
