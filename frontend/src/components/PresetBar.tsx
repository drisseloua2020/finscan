import { Save } from "lucide-react";
import { ScannerPreset, ScannerRunRequest } from "../lib/types";

interface Props {
  presets: ScannerPreset[];
  activeRequest: ScannerRunRequest;
  onApply: (preset: ScannerPreset) => void;
  onSave: () => void;
}

export function PresetBar({ presets, onApply, onSave }: Props) {
  return (
    <section className="border border-line bg-white">
      <div className="flex flex-col gap-2 border-b border-line bg-slate-100 px-2 py-2 lg:flex-row lg:items-center lg:justify-between">
        <div className="text-xs font-black uppercase text-slate-600">Scanner Presets</div>
        <button className="inline-flex items-center gap-2 border border-line bg-white px-2 py-1 text-xs font-bold text-ink hover:bg-slate-50" type="button" onClick={onSave}>
          <Save className="h-3.5 w-3.5" />
          Save Current
        </button>
      </div>
      <div className="flex flex-wrap gap-2 p-2">
        {presets.map((preset) => (
          <button key={preset.id} className="border border-line bg-panel px-2 py-1 text-left text-xs hover:bg-slate-100" type="button" onClick={() => onApply(preset)} title={preset.description}>
            <span className="font-black text-ink">{preset.name}</span>
            {preset.is_default && <span className="ml-1 font-bold text-slate-500">default</span>}
          </button>
        ))}
      </div>
    </section>
  );
}
