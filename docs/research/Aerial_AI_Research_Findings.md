# Aerial computer vision for public safety: research findings

**Date:** 26 December 2026
**Type:** targeted review, not a systematic one. No experiment or benchmark was run.
**Follows:** `Aerial_AI_Project_Feasibility.md`

## 1. Bottom line

Build an offline tool that helps a person search recorded drone footage for people who need **search and rescue (SAR)**. Do not build armed-person detection.

- **Feasible:** a research prototype on open SAR data, with no drone purchase and no flights.
- **Not shown:** dependable performance at night, in blur, from high altitude or in new places.
- **Main scientific risk:** false alarms and missed people both change when conditions change.
- **Synthetic data:** a supplement to test, never proof of real-world performance.
- **First step:** a learning exercise on household objects, then a written protocol with a false-alarm budget.

This report contains no weapon data and no training or airborne deployment method for detecting armed people. A false positive there can get an unarmed person confronted or hurt, and the same pipeline is a targeting component.

## 2. Assumptions to challenge

| Assumption | Problem | Safer replacement |
| --- | --- | --- |
| An image shows who is a safety concern | Intent and legality are not visible; a handheld object covers only a few pixels | Flag observable, benign conditions: a person in water or wilderness |
| Human review makes errors harmless | Reviewers over-trust alerts or start ignoring them | Show evidence and uncertainty; measure the reviewers too |
| GTA V images solve data scarcity | A domain gap remains and game terms restrict reuse | Real data first; an open simulator for controlled tests |
| A good benchmark score means it works | Scores drop on new places, altitudes, light and cameras | Test on whole unseen locations and flights |
| False positives can be tuned away | A higher threshold trades them for missed people | Set a false-alarm budget and report the recall it gives |
| It can run on an ESP32-class board | 8 MB PSRAM leaves little room for high-resolution tiled detection | A computer first; edge hardware is a later question |
| The idea is new | Aerial weapon detection is already published | Seek novelty in evaluation: honest false-alarm measurement |

## 3. Architecture comparison

Start with two models: Faster R-CNN as a baseline and one permissively licensed transformer, both on image tiles. Data and conditions are likely to matter more than the choice among modern detectors.

| Model | Type | COCO AP, author or vendor reported | License | Fit |
| --- | --- | --- | --- | --- |
| Faster R-CNN | Two-stage CNN | Not compared | Depends on implementation | Well-understood baseline |
| [RT-DETR-R50](https://arxiv.org/abs/2304.08069) | Real-time transformer | 53.1 | Not checked | Mature reference |
| [D-FINE-L](https://github.com/Peterande/D-FINE) | Real-time transformer | 54.0 | Apache-2.0; some pretraining data has extra terms | Good second model |
| [RF-DETR Medium](https://github.com/roboflow/rf-detr) | Real-time transformer | 54.7 | Apache-2.0 up to Large | Good second model; vendor-measured |
| [YOLO26m](https://docs.ultralytics.com/models/yolo26/) | One-stage | 53.1 | AGPL-3.0 or paid | Small-target features; restrictive license |

COCO figures come from ground-level photos and differing setups. They do not rank models for aerial footage.

**Small-object techniques with measured aerial gains:**

- [SAHI](https://arxiv.org/abs/2202.06934) slices the image at inference. On VisDrone it added about 5 AP50 points to three detectors, and 12.7 to 14 points with slice-based fine-tuning. Compute grows with the number of slices, and large objects can produce new false positives.
- [Normalized Wasserstein Distance](https://arxiv.org/abs/2110.13389) replaces box overlap for tiny boxes. On AI-TOD it raised Faster R-CNN from 11.1 to about 17.6 AP, still low in absolute terms.

Leave open-vocabulary and vision-language detectors out of the first prototype. Free-text prompts widen what the system can be asked to find and make errors and misuse harder to bound.

## 4. Open datasets

Use SeaDronesSee or WiSARD as the main dataset. Both target SAR and their pages state reuse terms.

| Dataset | Content | Size | Stated terms |
| --- | --- | --- | --- |
| [SeaDronesSee](https://github.com/Ben93kie/SeaDronesSee) | People and boats at sea | Detection v2: 8,930 train, 1,547 val, 3,750 test | CC0 1.0 (data), MIT (code) |
| [WiSARD](https://sites.google.com/uw.edu/wisard/) | Wilderness SAR in Washington state, visual and thermal | 26,862 visual, 29,989 thermal, 15,453 synchronized pairs | MIT-style text written for software; confirm with authors |
| [NOMAD](https://arxiv.org/abs/2309.09518) | 100 actors walking, lying, hiding; 10 visibility levels | 42,825 frames | Paper is CC BY 4.0; dataset terms not checked |
| HERIDAL, SARD | Mountain and forest SAR | HERIDAL small; SARD about 1,981 frames | Secondary sources report CC BY; not verified |
| [VisDrone](https://github.com/VisDrone/VisDrone-Dataset) | Urban and rural, 14 Chinese cities | 10,209 images; 288 videos (261,908 frames) | **No license stated on the repository** |
| [AI-TOD](https://github.com/jwwangchn/AI-TOD) | Tiny objects from several aerial sources | Benchmark | CC BY-NC-SA 4.0, plus source-dataset terms |

Notes:

- The original VisDrone paper (2018) lists 263 videos; the repository (2019 version) lists 288.
- The [SeaDronesSee paper](https://arxiv.org/abs/2105.01922) reports over 54,000 frames, altitudes of 5 to 260 m and angles of 0 to 90 degrees.
- A public download does not mean free reuse. Record the terms of every dataset and pretrained checkpoint before training.

## 5. Research worth reading first

- [VisDrone challenge paper](https://arxiv.org/abs/1804.07437): the usual drone detection benchmark.
- [Small object detection survey, 2025](https://arxiv.org/abs/2503.20516): techniques, datasets, metrics.
- [Maritime SAR survey](https://arxiv.org/abs/2411.07649): datasets and synthetic data at sea.
- [Synthetic data for aerial human detection](https://arxiv.org/abs/2405.15203): cross-dataset tests.
- [Aerial person detection survey](https://spj.science.org/doi/10.34133/remotesensing.0474): **could not be opened (403)**. It is directly relevant, so read it yourself.
- [AegisBench](https://arxiv.org/abs/2611.00077): stress tests of SAR detectors. A new workshop paper by two high-school authors, so treat it as preliminary.
- Aerial weapon detection is already published, for example [a 2024 IJDCF paper](https://www.irma-international.org/article/dangerous-objects-detection-using-deep-learning-and-first-responder-drone/367034) from Naif Arab University. The idea is not new, and high scores there do not show field reliability.

## 6. Aerial imaging challenges

Altitude sets the ceiling. These values are **geometry, not measurements**, for a straight-down camera with an 84 degree horizontal field of view and a 1920-pixel width:

| Height | Ground per pixel | Lying person, 1.7 m | Person from above, 0.5 m | Handheld object, 0.2 m |
| --- | --- | --- | --- | --- |
| 30 m | 2.8 cm | 60 px | 18 px | 7 px |
| 60 m | 5.6 cm | 30 px | 9 px | 4 px |
| 120 m | 11.3 cm | 15 px | 4 px | 2 px |

Resizing a 1920-pixel frame to a 640-pixel model input divides these by three, so process tiles.

| Challenge | What goes wrong | Response |
| --- | --- | --- |
| Small objects | Too few pixels to tell a person from a rock or buoy | Tiled inference; limit and record altitude |
| Low resolution, compression | Detail is lost before the model sees it | Keep original files; do not train only on clean frames |
| Motion blur | Smear when the drone moves or yaws | Fast shutter; reject blurred frames and say so |
| Low light | Recall can collapse | Treat night as unsupported unless tested; study thermal separately |
| Viewing angle | Straight-down and oblique people look very different | Train and report by camera angle |
| Occlusion | Trees, water and debris hide most of a body | Report recall by visibility level |

**Stress-test results:**

- In AegisBench, a simulated 4.5-stop exposure loss took recall to **zero** for all three detectors, from 0.75 to 0.89 on clean images.
- On their real night images, 2 of 759 people were found. The authors note this mixes darkness with a change of dataset.
- Severe simulated motion blur took recall on HERIDAL to near zero.
- A [general robustness benchmark](https://arxiv.org/abs/1907.07484) (not drone imagery) found detectors fall to 30 to 60% of clean performance on corrupted images.

## 7. Synthetic data and the sim-to-real gap

Synthetic images can supplement real data. They cannot replace it and must never be the evidence that the system works.

The clearest numbers come from [RarePlanes](https://arxiv.org/abs/2006.02963), which detects **aircraft in satellite imagery**, so they are only indicative for drones and people:

| Training data (Faster R-CNN) | mAP 0.5:0.95 on real images |
| --- | --- |
| Real only | 73.3 |
| Synthetic only | 54.9 |
| Synthetic pretraining, then 10% of the real data | 69.2 |

Evidence closer to this task is mixed:

- In aerial human detection, synthetic data narrowed the gap for most test sets but widened it sharply for some. It helped more when **more real data** was used.
- At sea, the survey reports that GTA V pretraining plus real fine-tuning can beat real-only training, but performance was still not competitive.

**Why simulated models fail in the field:**

- **Appearance:** textures, lighting, water and vegetation differ.
- **Sensor:** simulators often lack real noise, compression, blur and rolling shutter.
- **Content:** poses, clothing and occlusion are less varied.
- **False positives:** the rocks, debris, animals and foam that fool a model may be missing from the simulated world.
- **Labels:** a simulator can label a person no human could see in the image.

**GTA V:** do not build the dataset from it. Rockstar's [terms](https://www.rockstargames.com/legal) (updated 28 February 2025) explicitly bar using its content for **generative** AI. That clause does not squarely cover a detector, but I found no permission to build or share a training set. Use your own Blender scenes or an open simulator, with assets licensed for machine learning.

**Comparison to run:** real only, synthetic only, and synthetic plus real, with the same amount of real data and training budget, scored on the same unseen real footage.

## 8. Technical feasibility

| Goal | Verdict | Reason |
| --- | --- | --- |
| Detect people in daylight SAR recordings | Feasible | Open datasets and mature detectors |
| Keep false alarms low on new terrain | Uncertain; this is the research question | Performance shifts between datasets and conditions |
| Work at night, in blur or from high altitude | Not to be assumed | Too few pixels or severe recall loss |
| Full-resolution detection on ESP32-S3 | Not realistic for a first project | [8 MB PSRAM](https://docs.espressif.com/projects/esp-board-manager/en/latest/references/boards/esp32_s3_eye.html) and a microcontroller |
| Tell armed from unarmed people from the air | Not recommended | Few pixels, look-alike objects, no view of intent, serious harm from errors |
| Claim a new detection idea | Unlikely | The area is well published |

- The main practical risk is skills, since you are still at the idea stage with ML.
- A single GPU, local or rented, should be enough for small models. This is an estimate, not a measurement.
- A realistic contribution: **does a false-alarm budget set on one dataset still hold on another?**

## 9. Evaluation that limits false positives

Fix a false-alarm budget first, then report how many people are still found within it.

**Do not optimise false positives alone.** In SAR a missed person is the worse error, and a detector that never alerts has no false positives. An empty result must never read as "nobody there".

**Rarity:** suppose a person appears in 1 of every 1,000 frames and recall is 80%. A 1% per-frame false-positive rate gives about **7 correct alerts in 100**. At 0.1% it gives about 44.

| Measure | Why |
| --- | --- |
| False alerts per hour of footage, once per tracked event | Matches what a reviewer experiences; frame counts mislead |
| Recall at the fixed budget, per person and event | Shows the price of fewer alarms |
| Precision, stating how common people are in the test footage | It changes with prevalence |
| Results by altitude, angle, light, blur, terrain, visibility | Averages hide failures |
| Calibration of confidence scores | Modern networks are [often poorly calibrated](https://arxiv.org/abs/1706.04599) |
| Reviewer accuracy and time, with and without the tool | The person is part of the system |

**Rules that keep numbers honest:**

1. Split by location, flight and day. Neighbouring video frames never cross splits.
2. Include long stretches with no people and many look-alikes.
3. Set thresholds on validation data only. Open the locked test set once.
4. Test on a second dataset the model never saw.
5. Give confidence intervals by resampling whole flights.
6. Zero false alarms in N independent hours is not zero: the 95% upper bound is still about 3/N per hour.

**[Conformal risk control](https://arxiv.org/abs/2208.02814)** is worth trying for the threshold. It bounds the expected value of a loss that falls steadily as the threshold rises, which fits capped false detections per frame or clip. It does not fit tracked events, which can split as the threshold rises. It assumes calibration and new data are exchangeable, which a new location can break.

**Human review:** show the original frames, the box, the confidence and a "not sure" choice, and manually review a sample of clips with no alerts. A [systematic review of automation bias](https://doi.org/10.1136/amiajnl-2011-000089) lists training, accountability, and presenting information rather than recommendations among mitigations. Its setting is mostly healthcare, so test these with your own reviewers.

## 10. Privacy, ethics and law

Build the prototype on existing datasets, with no flights and no new filming of people. That removes most legal exposure, though dataset footage can still contain identifiable people. **This is research orientation, not legal advice, and your country was not stated.**

| Area | What applies | What to do |
| --- | --- | --- |
| Data protection (EU GDPR) | Identifiable images are personal data. Large-scale systematic monitoring of public areas [requires an impact assessment](https://gdpr-info.eu/art-35-gdpr/) | Minimise, restrict access, delete on schedule; see [research safeguards](https://gdpr-info.eu/art-89-gdpr/) |
| [EU AI Act: scope](https://ai-act-service-desk.ec.europa.eu/en/ai-act/article-2) | Research and pre-market testing are excluded, real-world testing is not. Exclusively military use is outside the Act | Do not rely on the exemption once others use the tool |
| [EU AI Act: high risk](https://ai-act-service-desk.ec.europa.eu/en/ai-act/annex-3) | Listed uses include some law-enforcement tools and prioritising emergency dispatch. Duties apply from [2 December 2027](https://ai-act-service-desk.ec.europa.eu/en/ai-act/article-113) | Get advice before any operational SAR or police use |
| Biometric identification | Real-time remote biometric identification in public spaces for law enforcement is prohibited, with narrow exceptions | Add no identification of any kind |
| [EU drone rules](https://www.easa.europa.eu/en/domains/drones-air-mobility/operating-drone/open-category-low-risk-civil-drones) | Operator registration and pilot competency; no flying over assemblies in the open category | Not needed for the offline prototype |
| Saudi Arabia and elsewhere | Official Saudi drone and data protection texts could not be opened; rules vary widely | Check the aviation and data protection authorities before any flight or filming |

**Ethical limits to write into the project:**

- No face recognition, identity, demographic or weapon classes.
- No tracking of a person across recordings.
- No live drone link, location targeting, or automated alert to any authority.
- A trained person makes every decision and can ignore the tool.
- Supervisor or ethics-committee review before involving volunteers, and written consent from anyone filmed.

Person detection is dual-use, since the same model can serve surveillance. Do not publish trained weights without use restrictions and a clear statement of tested limits. A license clause alone will not stop misuse.

## 11. Roadmap

Move to the next phase only when its gate passes. The numbers are proposed starting points, not standards.

| Phase | Work | Gate to continue |
| --- | --- | --- |
| 0. Basics | Classify harmless household objects, real and synthetic | You can explain splits, precision, recall and one failure |
| 1. Protocol | Write the question, false-alarm budget, data terms and limits | Supervisor agrees before any SAR training |
| 2. Data | Get SeaDronesSee; inspect labels; regroup by video or flight; hold out your own test set | No footage shared across splits |
| 3. Baseline | Faster R-CNN, then one Apache-licensed transformer, with and without tiling | Results repeat across 3 random seeds |
| 4. Stress test | Altitude, angle, light, blur, empty footage; a second dataset | Failure conditions written down |
| 5. Synthetic study | Compare real, synthetic and mixed training | Keep synthetic only if it helps on real validation footage |
| 6. Review tool | Offline viewer with boxes, uncertainty and "not sure" | A small reviewer study shows no loss of accuracy |
| 7. Report | One locked-test run, limits, dataset and model notes | Claims match tested conditions |

- Start with a budget such as one false alert per minute of footage, then tighten it with reviewers.
- If recall at that budget is too low to be useful, stop at phase 4 and report that result.
- Field trials, edge hardware and live video are outside this roadmap.

## 12. Verification status

**How sources were checked:**

- Most papers were checked from the arXiv page or selected sections, not read in full.
- COCO figures for RF-DETR, D-FINE and YOLO26 are developer-reported on differing hardware.
- EUR-Lex was partly unavailable, so AI Act wording comes from the European Commission's AI Act Service Desk, and GDPR wording from the unofficial gdpr-info.eu.

**Not opened or not confirmed:**

- The official HERIDAL and SeaDronesSee websites.
- Saudi aviation (GACA) and data protection (SDAIA) pages.
- The SPJ aerial person detection survey (403).
- The 2025 paper (DOI `10.4018/IJDCF.393088`): the link redirects to IGI Global, which refused the request (429), so its title, authors and content are unconfirmed.

**Your earlier note:**

- Its VisDrone counts match the official repository.
- Its ESP32-S3-EYE memory and camera figures match Espressif's page (OV2640 2 MP camera, 8 MB PSRAM, 8 MB flash).
- The 2024 paper exists. The 2025 paper is unconfirmed, as above.
