// Puts the finished page where the Python server looks for it.
import { cpSync, rmSync } from "node:fs";

rmSync("../page", { recursive: true, force: true });
cpSync("out", "../page", { recursive: true });
