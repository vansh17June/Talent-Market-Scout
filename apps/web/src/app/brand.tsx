import { Radar } from "lucide-react";
export function Brand() {
  return (
    <span className="brand">
      <i>
        <Radar size={25} />
      </i>
      Talent Market Scout
    </span>
  );
}

export function Scope() {
  return (
    <div className="scope" aria-hidden>
      <span />
      <span />
      <span />
      <span />
    </div>
  );
}
