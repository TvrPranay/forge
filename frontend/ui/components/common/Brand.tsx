import Image from "next/image";
import teklozy from "@ui/assets/brand/teklozy.png";

export function Brand() {
  return (
    <div className="flex items-center gap-3">
      <span className="font-display text-2xl font-display">FORGE 2027</span>
      <span className="hidden font-mono text-[0.6rem] uppercase text-grey sm:inline">Edition 01 · Powered by</span>
      <Image src={teklozy} alt="Teklozy" width={86} />
    </div>
  );
}
