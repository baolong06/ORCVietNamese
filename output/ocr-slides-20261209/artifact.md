# Part 2: Vietnamese handwriting OCR

Append seven slides to the seven-slide Hamilton deck, preserving its first seven
slides and Canva-derived blue/white design. Deliver a combined 14-slide editable
PowerPoint and a separate seven-slide Part 2 for convenient reuse. No Spaces
connector is available; continue the authorized local PPTX workflow.

Primary source: Nguyen, Vo, Nguyen, UIT-HWDB (2022), arXiv:2211.05407, Section IV-A
and Algorithm 1. VNOnDB supplies real handwriting trajectories and ground truth.
IAM supplies stroke/background intensity statistics modelled with Beta
distributions. Preserve the diagram's image branch and separate label-review
branch as native editable shapes. This is the published dataset's construction,
not a new dataset-generation experiment performed by the students.

Dataset release repository provides all three levels, including 1,144 paragraphs.
Project protocol pins 119,162 images and source-group train/validation/test
partitions. Do not describe this split as verified writer independence or a new
independent test corpus. No test labels enter model training or model selection.

Model evidence: six completed runs imported from Kaggle session-output-031,
checkpoint SHA256/test identity verified again for this deck. Five word epochs,
60 joint line/paragraph epochs, greedy CTC for test, no LLM postprocessing in
scores. ConvText alone has train-only context targets produced with an LLM,
but its inference needs only image input. Do not imply the auxiliary objective
outperformed the other models or that the architecture reproduces a paper.

Seven-slide Part 2 outline: topic/application; dataset construction diagram;
dataset sizes/splits; CNN/sequence/CTC theory and six architectures;
training/implementation/demo; complete test CER comparison; actual diacritic
error and limitations. Full primary links and implementation qualifications in
speaker notes. First section and original files remain intact.
