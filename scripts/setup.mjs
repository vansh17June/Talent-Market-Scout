import { randomBytes } from "node:crypto";
import { existsSync, readFileSync, writeFileSync } from "node:fs";
import { fileURLToPath } from "node:url";

process.chdir(fileURLToPath(new URL("../", import.meta.url)));
const generate = () => randomBytes(32).toString("hex");
const shared = generate();
const password = generate();
const files = {
  ".env": "POSTGRES_PASSWORD=" + password + "\n",
  "apps/web/.env.local": readFileSync("apps/web/.env.example","utf8")
    .replace("AUTH_SECRET=", "AUTH_SECRET="+generate())
    .replace("INTERNAL_API_SECRET=", "INTERNAL_API_SECRET="+shared),
  "services/scout/.env": readFileSync("services/scout/.env.example","utf8")
    .replace("INTERNAL_API_SECRET=", "INTERNAL_API_SECRET="+shared)
    .replace(":password@", ":"+password+"@")
};
if (Object.keys(files).some(existsSync)) {
  console.error("Existing local configuration found. Keep the same internal secret in both apps and follow the README to complete setup.");
  process.exit(1);
}
for (const [file,body] of Object.entries(files)) {
  writeFileSync(file,body,{flag:"wx",mode:0o600});
}
console.log("Local demo settings created. Start Docker and run docker compose up --build.");
