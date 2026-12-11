import { Gauge } from "lucide-react";
import { Card, CardHeader, CardTitle, CardDescription } from "@/components/ui/card";
import { RadioGroup, RadioCard } from "@/components/ui/radio-group";

export type ConfigValues = {
  model: string;
  visualOnly: boolean;
  inputUnit: "word" | "line" | "paragraph";
};

type Props = {
  models: { key: string; label: string; description: string; disabled?: boolean; supportsLLM?: boolean }[];
  value: ConfigValues;
  onChange: (next: ConfigValues) => void;
};

export function ConfigPanel({ models, value, onChange }: Props) {
  const setModel = (model: string) => onChange({ ...value, model });
  const supportsLLM = Boolean(models.find(model => model.key === value.model)?.supportsLLM)
    && value.inputUnit !== "paragraph";

  return (
    <Card>
      <CardHeader>
        <div>
          <CardTitle className="flex items-center gap-2">
            <Gauge className="h-4 w-4 text-lavender-500" /> Model & processing
          </CardTitle>
          <CardDescription>Chọn mô hình OCR đã sẵn sàng để nhận dạng và đối chiếu.</CardDescription>
        </div>
      </CardHeader>

      <RadioGroup value={value.model} onValueChange={setModel} className="gap-2">
        {models.map((m) => (
          <RadioCard
            key={m.key}
            value={m.key}
            label={m.label}
            description={m.description}
            disabled={m.disabled}
            className={m.disabled ? "cursor-not-allowed opacity-60" : undefined}
          />
        ))}
      </RadioGroup>

      <label className="mt-4 flex items-center gap-2 text-sm text-ink">Loại ảnh
        <select value={value.inputUnit} onChange={event => onChange({ ...value, inputUnit: event.target.value as ConfigValues["inputUnit"] })}
          className="rounded-lg border border-lavender-100 bg-white p-2">
          <option value="word">Word · ảnh từ</option><option value="line">Line · ảnh dòng</option>
          <option value="paragraph">Paragraph · ảnh đoạn</option>
        </select>
      </label>

      <label className="mt-4 flex items-center gap-2 text-sm text-ink">
        <input type="checkbox" checked={value.visualOnly || !supportsLLM}
          disabled={!supportsLLM}
          onChange={event => onChange({ ...value, visualOnly: event.target.checked })} />
        OCR thuần · không LLM
      </label>
      {supportsLLM ? <p className="mt-1 text-xs text-ink-muted">Bỏ chọn để dùng LLM hỗ trợ từ văn bản OCR; ảnh không được gửi đến API.</p> : null}

    </Card>
  );
}
