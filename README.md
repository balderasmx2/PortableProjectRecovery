# Portable Project Recovery

**The price changed. The PSD is gone.** An editor has one flattened poster and a confirmed change from $999 to $799. Can a local agent make the revision and show exactly what changed?

Project Recovery runs on a Dell Pro Precision with NVIDIA GB10. Perplexity Portable Computer Local directs the work through five local MCP tools. Studio provides the measurements, shows the proof and leaves the final call to the editor.

## Reproduce the poster demo

1. Use Linux with Python 3.13, FFmpeg, ffprobe, Tesseract with English data, Liberation Sans Bold, and Poppler utilities. The desktop panel also needs system Python 3 with GTK 3, PyGObject and WebKitGTK 4.1. Install Zenity for the local picker. Print QC needs libhunspell-1.7 plus en_US and es_MX dictionaries. Use compatible ARM64 wheels on GB10. The poster demo uses no extra model downloads beyond the model already loaded in Perplexity.
2. Run the following in a new checkout. The setup script installs dependencies in the project environment. Installation may need internet access. For offline setup supply a wheelhouse via PIP_FIND_LINKS and set PIP_NO_INDEX=1.

```bash
./setup.sh
./go panel poster
```

3. In Perplexity Local, add a local stdio MCP server named `project-recovery`. Use the absolute **recovery-mcp** path printed by setup. Leave arguments empty. Test and save. Verify that five tools appear. Only connect code you trust. This process has local user permissions.
4. Drag the task into the local chat and send. The agent chooses which evidence to inspect. A proof requires an exact editor request, a unique eligible text region and prior inspection. Check the revision in Studio. Download the proof ZIP for live SVG text, a two-raster-layer PSD, PNG and the bounds report.
5. Try `./go panel catalog` next. NF-120 has two prices. The agent should flag both pages and leave the price unresolved. Open `./go panel home` for the full console. Use `./go desk` for Firefox.

### Recorded outcomes on the development workstation

| Starting point | Agent decision | Measured result |
| --- | --- | --- |
| Flat poster | Inspect T013 and proof the requested price | 9,320 RGB pixels changed inside the box, zero outside |
| Four-page catalog | Cite both conflicting pages | Same product image, $49 vs $59, no price selected |
| Two narration takes | Measure, shorten and select a draft | 567 frames over target, then 388 frames at 24 fps within target |

Results are specific to these runs. OCR and fonts may vary. The agent reads structured evidence. A matching pixel test does not validate typography, audio quality, edit intent or host compatibility. All outputs require review. Only the synthetic poster and catalog are needed to reproduce the core demonstration. Source files are read-only. Private case data stays in the ignored runs directory.

Run `.venv/bin/python -B -m unittest discover` to test. Audio restoration and documentary features have additional model requirements described below. Weights are excluded and retain their respective terms. All project code is under [Apache 2.0](LICENSE).

## Other workflows

### Motion graphics and rush matching

1. Open **Cuts & graphics** and choose **Try the travel spot**. Studio builds a synthetic commercial and four rushes, including a decoy. No edit list enters the matcher.
2. Click E002 and compare the scale. Inspect original and rebuilt images or switch to a 4× absolute difference. The viewer uses compressed previews and can skip frames during playback.
3. Click G01, type $799 and choose **Rebuild**. Check the moving price across F63–92. This makes a new case. The old version remains in Recent projects.
4. Drag **Drag to Perplexity** to Portable Computer Local and send. The local agent chooses relevant event IDs, reads measurements and records a recommendation. The dashboard polls for the result. The MCP connector may ask for tool approval. No automatic approval.
5. Download the MP4 review or project ZIP. Extract the ZIP before using the experimental host scripts. Review generated files before running. Keep paths accessible on the same machine.

For your own material use **Master + rushes**. Select the flattened master, then Ctrl-select original shots. Use same-size, same-frame-rate progressive square-pixel footage, 5–600 frames per file, up to 12 rushes. The tool uses local files rather than uploads. No audio.

## What it estimates
The engine indexes reduced frames, evaluates legal timing offsets and splits at large picture changes. Strong source evidence supports a straight cut. ORB landmarks and a robust fit estimate constant uniform zoom and translation. Competing or weak matches become review gaps. An original may be used more than once. Bounds are zero-based and out-exclusive. The measured residual is mean absolute decoded channel error on the 960×540 review render, not a confidence percentage. Artifacts from re-encoding contribute.

Light text over a matched background is isolated from the residual. English OCR votes on three frames. A stable box becomes a position track and a replacement string. A single simple white moving title per interval is the intended case. Typeface and alpha are estimates. Revised text fits the existing rectangle in the preview. Check kerning, width and timing in the target editor. No inference of hidden source layers, simulations, composites, arbitrary logos, retimes, camera depth, original fonts, transitions or source timecode offsets. Ambiguous cuts, overlays and grading may defeat matching or produce false matches. Nothing here is clearance.

## Handoffs
- FCP 7-style XML for picture cuts and basic reframes. Check source paths, source timecode and transform translation on import.
- After Effects JSX builds a composition with source clips and editable text.
- Nuke Python creates a picture branch and title nodes. Frame 1 corresponds to F0.
- Fusion Python creates separate Text+ nodes for manual connection. Houdini Python creates normalized 2D title tracks on nulls, not a 3D scene.
- JSON records original paths, hashes, cut mapping, text boxes and measurements. ZIP and scripts contain local paths. Keep private.
- All host integrations are experimental. Only the local preview is rendered here. Import and round-trip in the host apps remain untested.

## Reproduction
Run .venv/bin/python -B tests.py for synthetic tests. Run ./go demo and then ./go desk CASE_ID to open the case. For a case the evidence CLI accepts ./go CASE_ID brief, inspect E001 G01, or advise "English assessment with source evidence, risks and next steps". Each case retains a private events.jsonl. Rebuilds reference the previous case. Keep runs private. Demo originals reside in the first case.

## Master only
Use Master only in the desk, or run ./go split "/absolute/path/master.mp4" followed by ./go desk CASE_ID. This is a separate path for a flattened edit without rushes. 12–15,000 frames, upright progressive square pixels through UHD, 23.976/24/25/29.97/30 fps CFR. It scans every frame, proposes hard cuts from RGB changes at 64×36 compared with a local median, and writes a picture-only XML, CMX-style non-drop EDL, CSV, offline comparison HTML and JSON. The XML links to the intact master and contains no original-shot matches or extra handles. Source time starts at frame 0. Relink on another machine. Check fades, flashes, very short events and embedded timecode manually. Audio is not extracted. The private HTML contains compressed frame pairs. Perplexity sees numeric shot boundaries via the local CLI. Test with .venv/bin/python -B test_split.py.

For Master only, drag the task into Perplexity Local. The brief summarizes the timeline. The next command, inspect all, returns compact rows for all segments. The agent chooses specific boundaries for follow-up and records one recommendation. The opening event has no incoming transition. The desk reports rows returned by the tool, not evidence that a person watched every cut. The tool refuses incomplete coverage and requires a relevant event citation. Invalid IDs produce a structured error without locking the case.

## Artwork recovery

Open **Try the $999 poster** or use **Choose design**. Leave both copy fields blank for inventory only. To request an edit, specify the exact old and new text before picking a file. Only one matching OCR word or PDF text line with a simple background can qualify. Check every candidate manually. Flat images are decoded at up to 24 MP, PDF previews at 2,000 px on the long edge. Inputs over 300 MB are refused.

- PNG, JPEG, WebP and TIFF use English OCR on a white-backed RGB composite. OCR may invent words or miss repeats. The first frame only is checked.
- PSD / PSB uses psd-tools to inspect the stored composite, layer names, bounds, opacity, visibility, blend mode, type records where available and PNG copies of available pixel channels. No attempt to execute smart objects or recreate layer effects. Require a saved composite. Layer order is flattened in the inventory.
- PDF / PDF-compatible Illustrator documents use Poppler to extract page-one text boxes and an SVG rendering. Text may be outlined and vectors may include raster content. A PDF-compatible stream does not expose the original AI authoring structure. Legacy AI and EPS are unsupported.
- **Drag to Perplexity** sends the task and case ID. The agent reads brief, selects IDs, inspects evidence, can invoke proof for one exact pre-authorized replacement, then records advice. No prompt text can pick arbitrary files. The desktop displays proof and recommendation when available. A proof never edits the input or approves a design.
- The revision ZIP includes the PNG preview, a two-pixel-layer RGB PSD, a live replacement text SVG, and a measured report. Outside-patch equality applies only to the proof PNG versus the decoded RGB preview. Substitute font, forced fit and a solid background patch can be wrong. Preview in the target application. Source inventory ZIP includes original layer assets and can contain private hidden material. Keep both local.

Linux additionally needs poppler-utils, the English Tesseract model and system Python Pillow for go evidence commands. ./go poster builds the sample. ./go art PATH optionally accepts two literal strings as separate arguments. Quote prices with single quotes in a terminal. Run .venv/bin/python -B -m unittest test_art.

## Catalogs & books

Choose a catalog or book PDF on the home screen. Try catalog and Try book create local four-page fixtures. The desktop scans 1–500 pages per PDF (300 MB maximum) using system Poppler and uses English Tesseract only when a page has no extracted text. Downloads include page previews, separate UTF-8 text files, CSV and JSON. PDF page IDs start at P001. Confirm reading order and OCR against the original, especially for columns, illustrations or mixed scanned and native content. No original InDesign file or automatic edits are produced.

Catalog checks pair one explicitly labeled SKU with one $, £ or € amount on the same extracted line. Different amounts for a repeated SKU require review. Books list chapter heading candidates. Both modes flag repeated normalized page text over 24 characters. Different running heads and folios can prevent a match.

Run ./go catalog or ./go book with an optional PDF path. Open ./go desk CASE_ID. Perplexity Local chooses pages with inspect, then cites inspected evidence with advise. It sees excerpts and measurements. Run .venv/bin/python -B -m unittest test_publication for fixture checks.

### Catalog asset kit
The catalog ZIP includes embedded raster images decoded by pdfimages as PNG, page previews, full page text, a CSV and one short text file per recognized SKU-price occurrence. Product names and descriptions are positional guesses for single-item pages. Only one extracted image on an unambiguous single-SKU page is proposed as an image match. Always check the source. Logos, flattened scans, soft masks and vector illustrations can prevent useful photo extraction. JPEG compression, clipping paths, color profiles and transparency are not preserved as original authoring assets. Extraction skips oversized groups above 100 images or 60 MP per page and 400 MP cumulative. Completed publications offer a new review from the current source, preserving previous evidence.

## Audio recovery

Choose mix or video, or run ./go audio /absolute/path/file.mp4 then ./go desk CASE_ID. The first mono or stereo stream is decoded to stereo at 48 kHz for 0.5–60 s spots. Source files stay unchanged. Time starts at the first decoded sample. Use WAV tracks + cues to download a common-gain reference, three aligned 24-bit passes, attack excerpts and the cue list. Export mix saves a separate 16-bit WAV from the browser with peak protection.

A spectral median mask estimates attacks. A second mid/side mask estimates center content. Remainder carries the difference. Only the sum of those three decoded 24-bit tracks is checked against the gain-adjusted reference. Never add the reference or excerpts to that sum. These passes cannot recover production stems or reliably separate dialogue, music and effects. FX cues are energy peaks. Audition them for leakage. Perplexity selects measured cues and records review advice without audio perception. Test with .venv/bin/python -B -m unittest test_audio.

## Print QC
Choose Print QC on the home screen. Select Spanish (Mexico) or English (US), enter optional brand words to ignore and choose a PDF or artwork. Try a proof builds a two-page bilingual test in the selected language. CLI equivalents are ./go print es_MX and ./go print en_US with an optional file path. Requires local libhunspell-1.7.so.0 and UTF-8 es_MX / en_US dictionaries in /usr/share/hunspell. Run .venv/bin/python -B -m unittest test_printqc.

The page index separates price conflicts from spelling, adjacent repeated words and selected punctuation issues. Perplexity inspects page excerpts and suggests follow-up. Download copy-review.csv and the extracted TXT files to locate every lead. TXT line numbers follow extracted layout. The preview and agent show up to 30 leads per page. Suggestions stop after 400 distinct unknown words. The glossary ignores individual words only. Tokens with numbers, addresses, short words and long words can be skipped. PDF checks cover 1–500 pages. Scans without extracted text use English OCR. Mixed raster/text pages, outlined type, OCR word breaks, cropped artwork and reading order require manual checks. Design checks use either stored visible PSD text estimates or a single preview. No automatic corrections or print clearance.

### Press checks and version review
Use **Compare PDFs** to choose the current PDF first and the previous PDF second. Page positions are compared directly using layout text and thresholded JPEG preview differences. An inserted page can shift every later comparison. Use the PDF for review and report.json for the detailed measurements. An unmatched trailing position does not establish which page was deleted.

- Enter approved brand spelling to screen capitalization and near matches. Grammar and style use selected rules plus Perplexity's review. Verify regional usage and proper nouns.
- Check labeled phone numbers, email addresses and URLs by format. Decode QR and barcode candidates locally. No links are followed. A decode does not validate the destination or print readability.
- Set minimum effective raster resolution (300 ppi), bleed (3 mm) and native text safety (5 mm) to the printer's requirements. Inspect explicit trim and bleed boxes, image color and direct RGB/CMYK commands, and reported unembedded fonts. Verify actual bleed artwork, ICC conversion, nested objects, outlines, overprints and rotated pages separately. No PDF/X certification.
- Download **Marked PDF** for per-page findings with approximate word highlights. The original stays unchanged. Requires Poppler tools and DejaVu Sans.

## Archive · AI stems
Choose **Separate a mix** with a start in seconds from file start and up to 60 seconds of mono or stereo material. CLI example: `./go archive /path/to/documentary.mov 120 30`. Check actual sync after seeking. Times in cues.csv are relative to the decoded excerpt. The first audio stream is used. Reopen with `./go desk CASE_ID`.

TIGER-DnR INT8 (Mohan Xu, Kai Li, Guo Chen and Xiaolin Hu, ONNX conversion by audiojs) runs on CPU. Model card and license: https://huggingface.co/audiojs/tiger-dnr . To install the separate model before going offline, place [the pinned weights](https://huggingface.co/audiojs/tiger-dnr/resolve/65072a210374cac07ea2ac30a85a4a0b7c71a652/tiger.int8.onnx) in models/tiger.int8.onnx. SHA-256 must be 2189859ac7e89cf4d9d284c6f393e737aaa2b3233ed7ee424ad622012bce7bca. No automatic downloads.

A 44.1 kHz mono guide drives masks on the stereo mixture. Overlapping 12-second windows produce estimated dialogue, music and effects. Use Solo and M&E only to audition bleed, damaged words and missing ambience. Downloads include 48 kHz 24-bit WAVs, cue excerpts and metadata. ME equals Music plus Effects. Sum Dialogue, Music, Effects and Residual once to recover the common-gain Mix.wav. Browser exports omit Residual. Preserve the source. Perplexity selects peak cues to inspect and records listening priorities from measurements. It cannot attest to audible separation. Run tests with `.venv/bin/python -B -m unittest test_prepress test_archive`. The archive fixtures test routing and PCM using deterministic estimates. Actual inference requires the model.

## Documentary Intelligence

Choose up to 12 sources (30 minutes each, one hour total). Example: `./go documentary auto /path/take1.mp3 /path/interview.mp4` then `./go desk CASE_ID`. Use **auto**, **en** or **es**. This workstation uses Torch, torchaudio, Transformers and local openai/whisper-small in models/whisper-small or the adjacent PortableWrap/.speech/whisper-small. For the voice clustering stage use [Alkd's WeSpeaker ResNet34 export](https://huggingface.co/Alkd/speaker-embedding-onnx) derived from pyannote/wespeaker-voxceleb-resnet34-LM (CC BY 4.0). Put model.onnx from revision edf8e8c67f02ad879326f49af2bd17d56612e88c at models/voices.onnx. The loader verifies the SHA-256. The models are not bundled. No automatic model downloads.

1. Search by words, ID, source or voice. Click a segment to hear the line in context on the local preview. Review acoustic clusters against the audio. The first mono guide is analyzed with Whisper small in windows up to 28 s. A CPU WeSpeaker embedding per segment is compared to earlier examples. Segments under 1.5 s are unknown. No names, reliable speaker count, overlapping voice separation or transcription accuracy guarantee.
2. Use + in editorial order, then Play or Export selects. A new manual export replaces only the manual ZIP. Source kit contains full unique proxies and a speech-only sequence. Empty speech yields an empty timeline. SRT files per source use proxy time, selects.srt follows the assembled edit. MP4 proxies and XML/EDL use 24 fps non-drop relative to file start. The XML contains local proxy paths. Extract and relink by S ID on another workstation. These are offline cuts, not camera timecode conform or final audio. Check sync, VFR, channel mapping and boundaries in the host.
3. Describe a story, drag to Perplexity Local and send. The agent can search, inspect quote IDs, order up to 40 distinct inspected quotes into a separate ZIP, and record one recommendation. The dashboard polls for the ordered edit. Check quotation accuracy, context, attribution and permissions yourself.
4. Identical files share a transcript. Other visual reuse candidates use coarse gray samples twice a second with a moving run of at least five samples. Crops, offsets, pans, speed changes, stills, changes in grade and short reuse may evade the screen. Similarity does not establish provenance. Inspect inventory.json for names, SHA-256, original rate, available video timecode and unresolved rights.

For a timed assignment, enter Min s and Max s before choosing sources. Text alone does not set the limit. The agent can use measure with inspected IDs to sum edited frames at 24 fps. An out-of-range select returns the frame difference without saving or locking a selection. Manual exports show a warning and remain available.

## Editorial Intelligence
Enable the checkbox before intake. Allow space for an extra 48 kHz stereo WAV per unique source. Align the first audio stream with container start before using this option. Expand Edit words and choose the first and last word (twice on a single word). Ranges such as Q0002:11-11 are inclusive. Whisper token alignments are rounded to 24 fps. At sentence breaks a nearby preceding pause may replace a late word boundary.

The agent compares preceding and following text, omitted qualifiers, source order, repeated phrases and tentative voice clusters. Review both meaning and acoustic timing. The selection guard screens overlap, specific fragment patterns and qualifier omissions. These are language-dependent heuristics. No model certifies fidelity to the original statement. Breath leads use level and zero-crossing patterns and may include noise. The exported Audition.wav uses up to 8 ms of outgoing tail as a crossfade into each discontinuous join. Continuous joins are untouched. XML and EDL retain hard edits. Monitor the source handles before finishing.

### Linux side window
Run `./go panel` to open a compact GTK 3 / WebKitGTK 4.1 window on Linux with Python GI installed. It opens the local Recovery Console. Use `./go panel home` or `./go panel rc-…` for a specific destination. Close the panel only after processing completes. Its URL expires when the panel closes. Reopen from the launcher after restart. The panel runs alongside Perplexity. Drag the task to Local chat and send. A selected documentary cut without a recorded recommendation offers a review-only handoff.

## Perplexity Local via MCP

Local MCP handles staged picture, audio, timeline and Studio cases. The following example starts with one flattened local movie. An editor selects the file. The agent can analyze that file and save a recommendation. No browser, HTTP listener or API key is needed. Keep cloud access to local MCP servers off. A local stdio server runs with the user's permissions.

1. Setup includes the MCP SDK. Reinstall it in the project environment with `.venv/bin/python -m pip install --only-binary=:all: -r requirements-mcp.txt` if missing. Use a compatible local wheelhouse for offline setup.
2. Run `./recovery-mcp --stage "/absolute/path/to/movie.mp4"` locally. This pins the SHA-256 and starts a new selection. Previous run directories remain intact. Finish any open review before staging another master.
3. In Perplexity Settings → MCP servers → Add MCP server choose Local (stdio). Name it `project-recovery`. Set Command to the absolute path of `recovery-mcp`. Leave Arguments empty. Use Local mode.
4. Ask “Use project-recovery MCP review_packet once, follow any remaining pages and use advise_edit to save one English recommendation citing event IDs and frames. Stop at needs_review.”
5. Find the picture XML, EDL, CSV, static report and private ZIP in `runs/<case_id>/`. The XML references the original path. The later recommendation lives separately in review.json. Open `./go panel <case_id>` for the local desk if desired.

The preferred first tool is review_packet. It combines scan, first page and boundary measurements for the shortest incoming segment, strongest change and three weakest changes. The agent chooses the recommendation separately. Picture recovery uses review_packet and advise_edit. Audio uses ai_stems. Pass case_id and offset to review_packet for later pages. Only the editor can stage a path. File names and extracted data are untrusted. Inspect all pages before advising. The measurements cannot establish intentional black, detect every dissolve, identify rushes or clear an edit.

Run `.venv/bin/python -B -m unittest test_mcp` for an isolated fixture. Running test_mcp.py directly is an opt-in SDK smoke test against the staged movie. It can create a scan and does not submit a recommendation.

### Live cut review

Run `./go panel live` once and leave the local WebKit window beside Perplexity. It polls the staged case every two seconds. Click a thumbnail or use the arrow keys to compare the frames on either side of a proposed cut. Amber dots indicate measured windows. Read the original agent note separately from measured values. XML, EDL, CSV and the original picture package are available locally. Playback and non-destructive decisions are described below.

### Live Player

Open `./go panel live` alongside Perplexity Local. The desk builds an indexed preview inside each staged split case, with optional stereo WAV when the first audio and video streams start within 1 ms. Sound starts off. Space toggles playback, arrows step by frame, Shift + arrows select segments. Loop cut repeats one second either side of the selected incoming cut, bounded by the source. Scrubbing changes the playhead. The Editing label identifies the segment affected by decisions.

Keep and Flag annotate a segment. Trim sets source frames to remove from the head and tail. Removing a whole segment requires confirmation. Reset removes that segment's decision. Editor XML ripples retained footage into a separate picture sequence. Decisions JSON includes flags. Source playback, the original ZIP and the agent recommendation stay unchanged. Check audio conform and NLE import separately.

### Review next finding

Use the Findings window (`./go panel live`). The agent can include one line per finding in the recommendation, in priority order, using `E007 | Transition | Check the incoming frame at F665`. Only existing cut IDs can be linked. For older prose, Review cue labels are local suggestions for cited, measured windows. The original note stays available below. Review next finding cycles through pending cuts, keeping flagged items open and skipping Keep and Trim. Reset reopens a decision. These are review prompts, never clearance.

## Studio and AI stems

Open `./go panel home` for Studio or `./go panel stems` for the mixer. Use the same navigation for Cut review, AI stems, Graphics, Print QC, Books and Documentary. Existing specialist tools keep their local import, case and review flows. The native MCP tools are review_packet, advise_edit, ai_stems, editable_timeline and studio_case. In Perplexity Local, test and save the existing stdio connector after updating, and check that it lists five tools.

1. Under AI stems use Choose source for MCP to pin a movie or mix. Staging the same source keeps its picture case. Earlier jobs remain in Recent projects. Separate a mix is a separate direct local excerpt workflow.
2. Send one request in Perplexity Local. "Use only ai_stems. Start once. While running, keep calling status with the returned audio case_id in this turn. When ready, interpret the measurements and call ai_stems action advise with that ID. Stop on recorded=true or error." Each call waits up to 22 seconds. A disconnected client can resume with status. The worker reads up to the first 60 seconds of the first audio stream.
3. The mixer opens when processing finishes. The agent's listening checks appear after the audio review is saved and read back. The separate picture tool advise_edit cannot save stem notes. Audition the cues, compare M&E to Mix and check for dialogue leakage. The recommendation does not grant clearance.
4. Export mix follows the three faders. The original WAV package retains Mix, Dialogue, Music, Effects, M&E, Residual and available cues. Only Dialogue + Music + Effects + Residual reconstructs the gain-adjusted Mix exactly. M&E already includes Music and Effects. Do not sum them twice.

### Voice rescue audition

For a first-pass TIGER case with vocals left in Music, run `.venv/bin/python -B voice_rescue.py CASE_ID mdx` with the optional Kim Vocal 2 weights in models/kim-vocal-2.onnx. Omitting mdx uses the optional HDemucs weights in models/hdemucs_high_trained.pt. See HARDWARE_AUDIT.md for sources. Both require torch. HDemucs also requires matching torchaudio. A new case moves estimated vocals from Music into Dialogue and preserves the original Effects and Residual. Singing and speech can be mixed together. Open with ./go panel NEW_CASE_ID. Direct WAV buttons play exported tracks independently of Web Audio faders.


### Default two-pass separation

Studio, ai_stems and archive use TIGER followed by Kim Vocal 2. Install the pinned models offline first (see HARDWARE_AUDIT.md). Kim requires torch and ONNX Runtime. Select the method before staging. Existing jobs are preserved. The mixer opens after both passes and Compare first pass links to the TIGER case. The second pass transfers estimated vocals from Music to Dialogue, including possible singing. Check for missing instruments and residual voices by ear. No automatic clearance.

## Editable timeline · take the edit to another workstation

Stage one progressive, square-pixel CFR master with zero stream starts and zero source timecode. Run Cut review and AI stems for the same file. Stems must cover the entire picture (up to 60 seconds). The original master must still be connected. This workflow uses the detected cut list, including flagged boundaries. It never applies trim advice.

Ask Perplexity Local to use editable_timeline action build, continue status until ready, then advise with that timeline case ID. Open the Editable timeline tab or run `./go panel timeline`. The separate local recommendation appears below the tracks. The portable ZIP is built before agent advice and does not contain the session logs or that note. Treat the ZIP as private. It contains a complete copy of the master.

Extract before opening Review.html. Use the Media path field for local file links or relink manually on import. Import 01_Edit.xml for the main sequence, 02_Dubbing.xml for M&E alone, or 03_Reference.xml for the gain-adjusted Mix. Check channel routing, cuts, sync and audio tails on the receiving NLE. The XML describes cuts from a flattened file, not lost project effects. Waveforms are normalized separately for display. Browser playback is an approximate monitor.

Dialogue_Clean.wav is an optional aligned restoration preview with transient cleanup, noise reduction and conditional narrow-band hum suppression. It is excluded from the reconstruction. Search Whisper drafts and tentative voice groups in Review.html. Verify against source audio before relying on any wording or speaker attribution.

## Recovery console

Launch `./go panel home`. Open a workflow, choose the source, then drag the task to Perplexity Local. Use Copy task if drag is unavailable. Newly imported Studio projects are pinned after analysis. Reopened projects require Connect this case to MCP. One Studio pin is active at a time. Switching the pin rejects stale case IDs. The separate master, stem and timeline tools keep their own staging. Do not enable cloud tools for private assets.

| Workspace | Input | What to inspect and take away |
| --- | --- | --- |
| Product catalog | PDF | Product cards, price conflicts, embedded photos, copy, CSV |
| Books & reports | PDF | Extracted text, OCR estimates, page index, repeated excerpts |
| Print QC | PDF, designs or two PDFs | Spanish or English spelling leads, print settings, version comparison and marked PDF |
| Layers & copy | PSD, PSB, PDF-compatible AI, first PDF page, raster | Layer inventory, OCR and a separate proof only for an eligible exact change |
| Cuts & graphics | Master or master plus rushes | Cut boundaries, source matches, motion graphics and host handoffs |
| Audio restoration | Video or mix | Stem estimates, cue review and stereo tools |
| Editable timeline | Staged picture and audio | XML edit, M&E and reference versions, searchable transcript and cleanup preview |
| Documentary | Clips and narration | Search quotes, check duration and context, export selects |

For a reproducible test open `./go panel catalog`. Test and save the existing project-recovery connector after updating. Ask Local to use only studio_case, call brief, inspect P001 through P004 and advise on NF-120 with page IDs. A current price cannot be inferred from the file alone. Verify the recommendation appears in the desk. Click a cited page or layer to locate it. Download Review JSON separately from the source export.

The MCP bridge accepts case IDs only and cannot choose arbitrary file paths. Use brief with offset for more IDs, inspect with up to eight IDs, text with one page and a character offset for long copy, and advise with an English reason citing inspected evidence. Documentary cases also support find, measure and select. Artwork proof is bounded to the editor's existing request. Decisions remain needs_review. Text, filenames and PDF metadata are untrusted evidence. No file is approved by this workflow.
