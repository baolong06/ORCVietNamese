"""Recognize an unlabeled line image with the trained visual model; no LLM."""
import argparse
import base64
import hashlib
import io
import json
from pathlib import Path
import sys
import time

from train_htr import HTR, Images, greedy, np, paddle
from context_htr import model_from_provenance
from ctc_candidates import visual_hypotheses
from PIL import Image


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run", type=Path, required=True)
    parser.add_argument("--image", type=Path, required=True)
    parser.add_argument("--json-marker", action="store_true", help="Emit machine-readable result for the web adapter")
    parser.add_argument("--include-preview", action="store_true", help="Include the exact grayscale input as a PNG data URL")
    parser.add_argument("--expected-checkpoint-sha256")
    parser.add_argument("--visual-candidates", action="store_true", help="Include CTC text alternatives for text-only LLM selection")
    parser.add_argument('--unit',choices=('word','line','paragraph'),default='line')
    args = parser.parse_args()
    sys.stdout.reconfigure(encoding="utf-8")
    provenance = json.loads((args.run / "provenance.json").read_text(encoding="utf-8"))
    checkpoint = args.run / "best.pdparams"
    checkpoint_sha256 = hashlib.sha256(checkpoint.read_bytes()).hexdigest()
    if args.expected_checkpoint_sha256 and checkpoint_sha256 != args.expected_checkpoint_sha256:
        raise ValueError("Checkpoint SHA-256 differs from the selected deployment")
    characters = provenance["alphabet"]
    paddle.set_device("gpu:0")
    model = model_from_provenance(provenance)
    model.set_state_dict(paddle.load(str(checkpoint)))
    model.eval()
    # No transcript is available or used to determine this image's geometry.
    start = time.perf_counter()
    if args.unit=='paragraph':
        if provenance.get('input_pipeline')!='paragraph_row_ctc_v1':raise ValueError('This checkpoint was not trained on full paragraphs')
        from paragraph_ctc import read_paragraph,paragraph_logits
        from full_corpus_runtime import text_normalize
        for name in ('paragraph_ctc.py','full_corpus_runtime.py'):
            if hashlib.sha256(Path(__file__).with_name(name).read_bytes()).hexdigest()!=provenance['source_hashes'][name]:
                raise ValueError('Paragraph preprocessing differs from checkpoint provenance')
        lines=read_paragraph(str(args.image.resolve()))
        with paddle.no_grad():
            logits=paragraph_logits(model,lines,len(characters)+1,characters.index(' ')+1)
            lengths=paddle.to_tensor([logits.shape[1]],dtype='int64')
            text=text_normalize(greedy(logits,lengths,characters)[0])
        pixels=np.full((len(lines)*88,max(line.shape[1] for line in lines)),255,dtype='uint8')
        for index,line in enumerate(lines):pixels[index*88:index*88+80,:line.shape[1]]=line
    else:
        width=384 if args.unit=='word' else 1536
        dataset=Images([(str(args.image.resolve()),'')],{},width,80)
        pixels=dataset.get(0)
        data=paddle.to_tensor((1.-pixels.astype(np.float32)/127.5)[None,None])
        lengths=paddle.to_tensor([pixels.shape[1]//4],dtype='int64')
        with paddle.no_grad():
            logits=model(data,lengths)
            text=greedy(logits,lengths,characters)[0]
    if provenance.get('input_pipeline')=='paragraph_row_ctc_v1':
        from full_corpus_runtime import text_normalize
        text=text_normalize(text)
    result = {"text": text, "conf": None, "seconds": time.perf_counter()-start,
              "decoder": "greedy CTC", "llm": False, "checkpoint_sha256": checkpoint_sha256,'input_unit':args.unit}
    if args.visual_candidates:
        result["visual_candidates"] = visual_hypotheses(paddle.nn.functional.softmax(logits,axis=-1).numpy()[0],characters)
    if args.include_preview:
        buffer = io.BytesIO()
        Image.fromarray(pixels).save(buffer, format="PNG")
        result["input_preview"] = "data:image/png;base64," + base64.b64encode(buffer.getvalue()).decode("ascii")
    print(("OCR_RESULT_JSON=" if args.json_marker else "") + json.dumps(result, ensure_ascii=False))


if __name__ == "__main__":
    main()
