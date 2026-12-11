import { useEffect, useMemo, useState } from "react";
import { MonitorPlay } from "lucide-react";
import { Header } from "@/components/Header";
import { Hero } from "@/components/Hero";
import { SectionHeading } from "@/components/SectionHeading";
import { ConfigPanel, type ConfigValues } from "@/components/ConfigPanel";
import { UploadCard, type UploadedImage } from "@/components/UploadCard";
import { ResultsPanel } from "@/components/ResultsPanel";
import { ProcessedImageCard } from "@/components/ProcessedImageCard";
import { ArchitectureSection } from "@/components/ArchitectureSection";
import { TrainingSection } from "@/components/TrainingSection";
import { BenchmarkSection } from "@/components/BenchmarkSection";
import { useGradioInfer } from "@/hooks/useGradioInfer";
import { resolveGradioUrl } from "@/lib/gradio";
import { ComparisonTable, trainingLabel, type ComparisonModel, type DatasetCounts } from "@/components/ComparisonTable";

const MODELS = [
  {
    key: "CNN–BiLSTM–CTC",
    label: "CNN–BiLSTM–CTC",
    description: "Macro CER test 12,82% · tốt nhất tổng thể trong sáu mô hình.",
    supportsLLM: true,
    disabled: false,
  },
];

export default function App() {
  const [config, setConfig] = useState<ConfigValues>({
    model: MODELS[0]!.key,
    visualOnly: true,
    inputUnit: "line",
  });
  const [comparison, setComparison] = useState<ComparisonModel[]>([]);
  const [datasetCounts, setDatasetCounts] = useState<DatasetCounts>();
  const [image, setImage] = useState<UploadedImage | null>(null);
  const { status, response, error, run, reset } = useGradioInfer();

  const gradioUrl = useMemo(() => resolveGradioUrl(), []);
  useEffect(() => {
    let cancelled = false;
    const load = async () => {
      try {
        const response = await fetch(`${gradioUrl.replace(/\/gradio$/, "")}/api/comparison`);
        if (!response.ok) return;
        const data = await response.json();
        if (!cancelled && Array.isArray(data.models)) {
          setComparison(data.models);setDatasetCounts(data.dataset_counts);
          const ready = (data.models as ComparisonModel[]).filter(model => model.ready);
          if (ready.length) setConfig(previous => ready.some(model => model.key === previous.model)
            ? previous : { ...previous, model: data.default_model ?? ready[0]!.key });
        }
      } catch { /* The existing OCR demo remains usable while status is unavailable. */ }
    };
    void load();
    const timer = window.setInterval(load, 30000);
    return () => { cancelled = true; window.clearInterval(timer); };
  }, [gradioUrl]);
  const comparisonModels = comparison.map(model => ({
    key: model.key, label: model.key, disabled: !model.ready,
    description: model.ready
      ? `Macro CER test ${((model.test_macro_cer ?? 0) * 100).toFixed(2)}%${model.llm_context_distillation ? " · có ngữ cảnh hỗ trợ khi train" : " · học trực tiếp từ ảnh"}`
      : trainingLabel(model),
    supportsLLM: model.supports_llm ?? false,
  }));
  const models = comparison.length ? comparisonModels : MODELS;
  const selectedModel = models.find(model => model.key === config.model);

  const onRun = async () => {
    if (!image) return;
    await run(image.file, config.model, false, !config.visualOnly && Boolean(selectedModel?.supportsLLM), config.inputUnit);
  };

  return (
    <div className="min-h-screen w-full">
      <Header />
      <Hero />

      <div className="mx-auto w-full max-w-6xl px-4 pb-20 sm:px-6">
        <section id="demo" className="mt-16 scroll-mt-20 sm:mt-20">
          <SectionHeading
            eyebrow="Demo trực quan"
            eyebrowIcon={<MonitorPlay className="h-3.5 w-3.5" />}
            title="Dùng thử nhận dạng trực tiếp"
            description="Chọn loại ảnh và mô hình để nhận dạng, đối chiếu kết quả OCR tiếng Việt."
          />
          <div className="grid gap-6 lg:grid-cols-[1fr_1.05fr]">
            <div className="flex flex-col gap-6">
              <ConfigPanel models={models} value={config} onChange={next => { setConfig(next); reset(); }} />
              <UploadCard
                inputUnit={config.inputUnit}
                value={image}
                onChange={setImage}
                onRun={onRun}
                isLoading={status === "loading"}
                canRun={Boolean(image) && !selectedModel?.disabled}
              />
            </div>
            <div className="lg:sticky lg:top-24 lg:self-start">
              <ResultsPanel
                status={status}
                response={response}
                error={error}
              />
            </div>
          </div>

          {response?.processed_image ? (
            <div className="mt-6">
              <ProcessedImageCard
                processedImage={response.processed_image}
                preprocessed={response.preprocessed}
                originalUrl={image?.url}
              />
            </div>
          ) : null}
          <ComparisonTable models={comparison} counts={datasetCounts} />
        </section>

        <ArchitectureSection />
        <TrainingSection />
        <BenchmarkSection />
      </div>

      <footer className="border-t border-lavender-100/60 bg-cream/60">
        <div className="mx-auto flex w-full max-w-6xl flex-col gap-1 px-4 py-10 text-center text-xs text-ink-soft sm:px-6">
          <p>DS107 · Vietnamese Handwriting OCR · 2026</p>
          <p>
            Backend: <code className="font-mono">{gradioUrl}</code>
          </p>
        </div>
      </footer>
    </div>
  );
}
