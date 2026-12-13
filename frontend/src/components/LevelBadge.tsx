import type { Level } from "../types";

export default function LevelBadge({ level }: { level: Level }) {
  return <span className={`badge ${level}`}>{level}</span>;   // text label, so colour is never the only signal
}
