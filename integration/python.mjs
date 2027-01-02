import { spawnSync } from "node:child_process";
import { existsSync } from "node:fs";
import { resolve } from "node:path";

const environment = resolve(process.env.VIRTUAL_ENV || ".venv");
const executable = resolve(environment, process.platform === "win32" ? "Scripts/python.exe" : "bin/python");
if (!existsSync(resolve(environment, "pyvenv.cfg"))) {
  console.error("Activate a Python virtual environment or create .venv in the Nexus repository.");
  process.exitCode = 1;
} else {
  const child = spawnSync(executable, process.argv.slice(2), { stdio: "inherit" });
  if (child.error) console.error(child.error.message);
  process.exitCode = child.status ?? 1;
}
