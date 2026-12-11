# Rebuild around the requested explanatory narrative

Keep 14 slides and blue/white typography reference, but rebuild body content.
This replaces list-based summaries with problem, solution, cases/dataset,
step-by-step processing, original-paper results and bounded project evaluation.
User explicitly requests a substantive rebuild. Retain original files.

Hamilton reference: Ira Pohl (1967), CACM 10(7),446–449, DOI 10.1145/363427.363463.
Warnsdorff minimum remaining degree; Pohl considers one additional level to break
ties. Reported original rule failed 12 times over five fixed move orderings of
all 64 starts. The second-level method succeeded from every 8x8 square in his
reported experiments and produced 20x20/40x40 tours. These are paper-reported,
not reproduced timings or the group's backtracking algorithm. Project results
remain the prior verified 125-start, 3-algorithm, 3-repeat experiment. Clearly
distinguish Pohl's tie-break from group's Warnsdorff + DFS backtracking.

OCR reference: UIT-HWDB paper 2211.05407, Section IV Transferring, Section V and
Table IV on PDF page 4. Source is a dataset construction and benchmark paper,
not a claim the students invented that pipeline. Render original model scores
as native table. Official Table IV word/line CER+WER values pinned in
sources/paper-results.json. Five original baselines differ from the six project
models and splits, so do not claim direct superiority from raw CER comparisons.

Actual CNN–BiLSTM trace captured on local GPU from best checkpoint joint epoch28,
SHA19e5...: original2048x181, normalized908x80, CNN[1,227,256], BiLSTM[1,227,256],
logits[1,227,212]. Actual top1 prefix t,h,15blank,à,nn,hh decodes thành. The
feature heatmap is rendered from the real feature tensor. It visualizes features,
not a localization/explanation claim. See build/trace_model.py and trace.json.

Seven-slide Part1 (including shared cover): cover; Hamilton problem; solution
with real tie example; input instances; solver walk-through; Pohl paper results;
group results/bridge. Seven-slide OCR: problem; solution/dataset construction;
dataset partitions; real image-to-feature processing; CTC and training; original
paper benchmark; project's six-model results and assessment. Speaker notes carry
method details and sources. Cover reused, body diagrams native. Finalize with
Artifact Tool and render final PPTX in native PowerPoint, inspect all pages.
