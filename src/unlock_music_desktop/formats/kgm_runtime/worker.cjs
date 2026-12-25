const fs = require("fs");
const crypto = require("crypto");
const KgmFactory = require(process.env.KGM_BUNDLE);

const KGM_HEADER = Buffer.from([0x7c, 0xd5, 0x32, 0xeb, 0x86, 0x02, 0x7f, 0x4b, 0xa8, 0xaf, 0xa6, 0x8e, 0x0f, 0xff, 0x99, 0x14]);
const VPR_HEADER = Buffer.from([0x05, 0x28, 0xbc, 0x96, 0xe9, 0xe4, 0x5a, 0x43, 0x91, 0xaa, 0xbd, 0xd0, 0x7a, 0xf5, 0x36, 0x31]);

async function main() {
  const KgmModule = await KgmFactory();
  const runtime = await KgmModule.ready;
  if (!runtime) throw new Error("KGM WASM module failed to initialize");

  process.stdin.setEncoding("utf8");
  let input = "";
  process.stdin.on("data", (chunk) => { input += chunk; });
  process.stdin.on("end", async () => {
    try {
      const request = JSON.parse(input);
      if (request.command !== "decode") throw new Error("unsupported command");

      const source = fs.readFileSync(request.source);
      const ext = String(request.ext || "").toLowerCase();
      const expectedHeader = ext === "vpr" ? VPR_HEADER : KGM_HEADER;
      if (source.length < expectedHeader.length || !source.subarray(0, expectedHeader.length).equals(expectedHeader)) {
        throw new Error(ext === "vpr" ? "Not a valid vpr file!" : "Not a valid kgm(a) file!");
      }

      const bufferSize = 2 * 1024 * 1024;
      const ptr = runtime._malloc(bufferSize);
      let decrypted = [];
      try {
        const prefixSize = Math.min(bufferSize, source.length);
        runtime.writeArrayToMemory(source.subarray(0, prefixSize), ptr);
        const headerSize = runtime.preDec(ptr, prefixSize, ext);
        if (!Number.isInteger(headerSize) || headerSize < 0 || headerSize > source.length) {
          throw new Error("Invalid KGM header size");
        }

        const remaining = source.subarray(headerSize);
        let offset = 0;
        while (offset < remaining.length) {
          const block = remaining.subarray(offset, Math.min(offset + bufferSize, remaining.length));
          runtime.writeArrayToMemory(block, ptr);
          runtime.decBlob(ptr, block.length, offset);
          decrypted.push(Buffer.from(runtime.HEAPU8.slice(ptr, ptr + block.length)));
          offset += block.length;
        }
      } finally {
        runtime._free(ptr);
      }

      const output = Buffer.concat(decrypted);
      fs.writeFileSync(request.output, output);
      process.stdout.write(JSON.stringify({ success: true, size: output.length, sha256: crypto.createHash("sha256").update(output).digest("hex") }));
    } catch (error) {
      process.stdout.write(JSON.stringify({ success: false, error: error && error.message ? error.message : String(error) }));
    }
  });
}

main().catch((error) => {
  process.stdout.write(JSON.stringify({ success: false, error: error && error.message ? error.message : String(error) }));
});
