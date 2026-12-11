import { useState } from "react";

type Scores = { cer: number; wer: number };
export type DatasetCounts = Record<"train" | "val" | "test", Record<string, number>>;
export type ComparisonModel = {
  key: string;
  model_type: string;
  status: string;
  ready: boolean;
  stage?: string | null;
  epoch?: number | null;
  parameters: number | null;
  selected_epoch?: number | null;
  validation: { cer: number; wer: number } | null;
  test: { cer: number; wer: number } | null;
  validation_by_kind?: Record<string, Scores> | null;
  test_by_kind?: Record<string, Scores> | null;
  test_macro_cer?: number | null;
  supports_llm?: boolean;
  llm_context_distillation?: boolean;
};

export function trainingLabel(model: ComparisonModel) {
  if (model.ready) return "Đã hoàn tất";
  if (model.status === "queued") return "Chờ huấn luyện";
  if (model.status === "failed") return "Huấn luyện gặp lỗi";
  if (model.status === "interrupted") return "Đã dừng";
  if (model.stage) {
    const stage = model.stage === "word" ? "Ảnh từ" : model.stage === "joint" ? "Line + paragraph" : "Ảnh dòng";
    return `${stage}${model.epoch ? ` · epoch ${model.epoch}` : " · nạp dữ liệu"}`;
  }
  return model.status === "evaluating" ? "Đang đánh giá" : "Đang chuẩn bị";
}

const percent = (value: number | undefined) => value === undefined ? "—" : `${(value * 100).toFixed(2)}%`;

export function ComparisonTable({ models, counts }: { models: ComparisonModel[]; counts?: DatasetCounts }) {
  const [unit, setUnit] = useState("line");
  if (!models.length) return null;
  return (
    <section className="mt-8 rounded-3xl border border-lavender-100 bg-white/80 p-5 sm:p-6" aria-label="So sánh mô hình OCR thuần">
      <h3 className="text-lg font-semibold text-ink">So sánh mô hình OCR thuần</h3>
      <p className="mt-1 text-sm text-ink-muted">Cùng cách chia dữ liệu, đánh giá bằng greedy CTC, không LLM hậu xử lý. CER/WER càng thấp càng tốt. Macro CER là trung bình CER của ba loại ảnh.</p>
      {counts ? <label className="mt-3 flex items-center gap-2 text-sm text-ink">Mức đánh giá
        <select value={unit} onChange={event => setUnit(event.target.value)} className="rounded-lg border border-lavender-100 bg-white p-2">
          <option value="word">Word · ảnh từ</option><option value="line">Line · ảnh dòng</option><option value="paragraph">Paragraph · ảnh đoạn</option>
        </select>
      </label> : null}
      <div className="mt-4 overflow-x-auto">
        <table className="w-full min-w-[720px] text-left text-sm">
          <thead className="border-b border-lavender-100 text-xs text-ink-muted">
            <tr>{["Mô hình", "Trạng thái", "Tham số", "Val CER", "Val WER", "Test CER", "Test WER", "Macro CER test"].map(label => <th key={label} className="px-2 py-3 font-medium">{label}</th>)}</tr>
          </thead>
          <tbody>
            {models.map(model => (
              <tr key={model.key} className="border-b border-lavender-50 last:border-0">
                <td className="px-2 py-3 font-medium text-ink">{model.key}</td>
                <td className="px-2 py-3 text-ink-muted">{trainingLabel(model)}</td>
                <td className="px-2 py-3">{model.parameters ? `${(model.parameters / 1e6).toFixed(2)} M` : "—"}</td>
                <td className="px-2 py-3">{percent((counts ? model.validation_by_kind?.[unit] : model.validation)?.cer)}</td>
                <td className="px-2 py-3">{percent((counts ? model.validation_by_kind?.[unit] : model.validation)?.wer)}</td>
                <td className="px-2 py-3">{percent((counts ? model.test_by_kind?.[unit] : model.test)?.cer)}</td>
                <td className="px-2 py-3">{percent((counts ? model.test_by_kind?.[unit] : model.test)?.wer)}</td>
                <td className="px-2 py-3 font-medium">{percent(model.test_macro_cer ?? undefined)}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <p className="mt-3 text-xs text-ink-muted">{counts ? `Train: ${counts.train[unit]} · Validation: ${counts.val[unit]} · Test: ${counts.test[unit]}. Tách nhóm nguồn chung cho cả ba mức.` : "Validation: 574 dòng. Test lịch sử: 201 dòng."} Chỉ hiện chỉ số cuối cùng khi mô hình hoàn tất và checkpoint đã được kiểm tra.</p>
      {models.some(model => model.llm_context_distillation) ? <p className="mt-2 text-xs text-ink-muted">HTR–ConvText học thêm mục tiêu ngữ cảnh trong lúc train; khi nhận dạng và tính các điểm trên, mô hình không gọi LLM.</p> : null}
    </section>
  );
}
