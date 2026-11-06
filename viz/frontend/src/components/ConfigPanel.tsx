import { Gauge } from "lucide-react";
import { Card, CardHeader, CardTitle, CardDescription } from "@/components/ui/card";
import { RadioGroup, RadioCard } from "@/components/ui/radio-group";

export type ConfigValues = {
  model: string;
};

type Props = {
  models: { key: string; label: string; description: string }[];
  value: ConfigValues;
  onChange: (next: ConfigValues) => void;
};

export function ConfigPanel({ models, value, onChange }: Props) {
  const setModel = (model: string) => onChange({ ...value, model });

  return (
    <Card>
      <CardHeader>
        <div>
          <CardTitle className="flex items-center gap-2">
            <Gauge className="h-4 w-4 text-lavender-500" /> Model & processing
          </CardTitle>
          <CardDescription>Mô hình đã huấn luyện mới, ảnh được chuẩn hóa tự động.</CardDescription>
        </div>
      </CardHeader>

      <RadioGroup value={value.model} onValueChange={setModel} className="gap-2">
        {models.map((m) => (
          <RadioCard
            key={m.key}
            value={m.key}
            label={m.label}
            description={m.description}
          />
        ))}
      </RadioGroup>

    </Card>
  );
}
