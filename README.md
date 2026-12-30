# Research Log

[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.24230498.svg)](https://doi.org/10.5281/zenodo.24230498)
[![tests](https://github.com/MHKhan50/agentic-ai-research-log/actions/workflows/tests.yml/badge.svg)](https://github.com/MHKhan50/agentic-ai-research-log/actions/workflows/tests.yml)

A public log of small, reproducible experiments, run on a MacBook M4 (16 GB).
Each folder has its own research question, code, tests, results from my own run, and honest limitations.

## Agentic AI and language models
| Date | Topic | Folder | Research question |
|---|---|---|---|
| Oct 2026 | ReAct paper follow-up | [`react-roman-urdu/`](react-roman-urdu/) | Does a ~3B local model keep ReAct tool-use accuracy on Roman Urdu vs English, and how stable is it? |
| Nov 2026 | Roman Urdu ReAct benchmark | [`roman-urdu-react-bench`](https://github.com/MHKhan50/roman-urdu-react-bench) (own repo) | Across 96 clinic questions, 4 local models and 2 spellings, how much less accurate is a ReAct agent in Roman Urdu than in English, which words cause it, and do a Roman Urdu example or translate-first help? |
| Oct 2026 | Urdu clinical speech-to-text | [`whisper-urdu-wer/`](whisper-urdu-wer/) | How many words does Whisper (tiny/base/small) get wrong on Urdu clinic conversations, and does it keep the clinical key terms? |
| Oct 2026 | Tool-call self-correction | [`tool-call-self-correction/`](tool-call-self-correction/) | Does schema-validator feedback fix a 3B local model's clinic tool calls, in English and Roman Urdu, and which errors does it miss? |
| Nov 2026 | Tool-call consistency (tau-bench follow-up) | [`tool-call-consistency/`](tool-call-consistency/) | When qwen2.5:3b or llama3.1:8b makes the same clinic tool call five times, how often is it right every time (pass^k) in English and Roman Urdu, and does wording or sampling cause the misses? |
| Oct 2026 | Validation gates and retries | [`toolguard-agent-benchmark/`](toolguard-agent-benchmark/) | How do a validation gate and bounded retries change task success and tool-call cost as tool failures increase? |
| Oct 2026 | Clinical note hallucinations | [`clinical-note-hallucination/`](clinical-note-hallucination/) | How many key facts does a 3B local model leave out of physiotherapy SOAP notes, how many sentences does it add without support, and is Roman Urdu worse? |
| Oct 2026 | Translate-then-draft for Roman Urdu notes | [`translate-then-draft/`](translate-then-draft/) | Does translating a Roman Urdu consultation into English before drafting keep more facts and the right body part, for qwen2.5:3b and llama3.1:8b? |
| Oct 2026 | Roman Urdu vs English SOAP benchmark | [`roman-urdu-soap-benchmark/`](roman-urdu-soap-benchmark/) | Across 20 physiotherapy consultations, do qwen2.5:3b and llama3.1:8b lose more facts and name the wrong body part or side in Roman Urdu, and how many notes would a safety gate send to a clinician? |
| Oct 2026 | Side rule for Roman Urdu notes | [`injured-side-rule/`](injured-side-rule/) | Does a prompt rule, a side-word glossary or one retry stop small local models dropping the injured side from Roman Urdu SOAP notes, and what does it cost? |
| Nov 2026 | Code side check for SOAP notes | [`side-mismatch-check/`](side-mismatch-check/) | If code compares the side words in the transcript with the note, how many wrong-side or missing-side notes does it catch, and how many safe notes does it flag? |
| Nov 2026 | Soft anatomy matching (RaTEScore follow-up) | [`anatomy-entity-match/`](anatomy-entity-match/) | Does RaTEScore-style soft matching of anatomy notice a wrong side or a wrong body part in SOAP notes, and how does it compare with a code check? |
| Nov 2026 | Local omission judge (MED-OMIT follow-up) | [`llm-omission-judge/`](llm-omission-judge/) | Can qwen2.5:3b or llama3.1:8b find the facts missing from 80 SOAP notes as well as keyword checks, and is it worse on Roman Urdu notes? |
| Nov 2026 | Contradicted label for the omission judge (MED-OMIT follow-up) | [`contradiction-label-judge/`](contradiction-label-judge/) | If qwen2.5:3b or llama3.1:8b may answer present, missing or contradicted, how many of 69 Roman Urdu notes with a wrong side or body part do they catch, and do they hide more missing red flags? |
| Nov 2026 | Key fact position in long records (Lost in the Middle follow-up) | [`lost-in-the-middle-clinic/`](lost-in-the-middle-clinic/) | When one safety fact sits somewhere in a 30-visit physiotherapy record, do qwen2.5:3b and llama3.1:8b find it equally well at every position, in English and Roman Urdu? |
| Oct 2026 | Agent memory poisoning (simulator) | [`memtrust-agent-memory-benchmark/`](memtrust-agent-memory-benchmark/) | How much do a trust filter and a corroboration rule cut poisoned-memory picks, and what benign success do they cost? |
| Oct 2026 | Tool permissions vs hidden instructions | [`agent-tool-policy-benchmark`](https://github.com/MHKhan50/agent-tool-policy-benchmark) (own repo) | How often do small local models follow a hidden instruction in a clinic note, in English and Roman Urdu, and which permission rule stops it without blocking real work? |
| Dec 2026 | Regression fixture for hidden instructions | [`tool-call-regression-fixture/`](tool-call-regression-fixture/) | Can ten fixed hidden-instruction attacks, scored per attack, show what a prompt or model change breaks, and does an argument check still stop all of them? |

## Papers with their own repositories
Experiments that became papers are maintained, with their paper and archived release, in their own repositories. The pilot folders above stay here because later experiments in this log reuse their data.

| Paper | Repository | Pilot folders in this log |
|---|---|---|
| Roman Urdu ReAct benchmark | [roman-urdu-react-bench](https://github.com/MHKhan50/roman-urdu-react-bench) | `react-roman-urdu/` |
| Roman Urdu vs English SOAP notes | [roman-urdu-soap-notes-benchmark](https://github.com/MHKhan50/roman-urdu-soap-notes-benchmark) | `clinical-note-hallucination/`, `translate-then-draft/`, `roman-urdu-soap-benchmark/` |
| Tool-call reliability (self-correction and pass^k) | [tool-call-reliability-bench](https://github.com/MHKhan50/tool-call-reliability-bench) | `tool-call-self-correction/`, `tool-call-consistency/` |

Research gaps I am tracking: [gap-bank.md](gap-bank.md)

## Data, AI and public policy
| Date | Topic | Folder | Research question |
|---|---|---|---|
| Oct 2026 | Air quality, Lahore | [`lahore-smog/`](lahore-smog/) | On what share of days did Lahore's PM2.5 exceed the WHO 24-hour guideline in the last year? |
| Oct 2026 | Air quality, six cities | [`pakistan-cities-air/`](pakistan-cities-air/) | How do six Pakistani cities compare on PM2.5, and which lack open monitoring data? |
| Oct 2026 | AI road-safety cameras, UK | [`uk-ai-road-cameras/`](uk-ai-road-cameras/) | How many AI phone/seatbelt camera flags could be wrong, and how much does human review matter? |
| Dec 2026 | Air-quality sensor outages, Beijing | [`air-quality-sensor-outages/`](air-quality-sensor-outages/) | When a PM2.5 sensor fails, how much better than repeating the last reading do neighbouring stations and a learned model estimate the current value, as the outage grows from 1 to 48 hours? |
| Dec 2026 | Demand-response herding, German grid | [`demand-response-herding/`](demand-response-herding/) | When many flexible loads each chase the cheapest hours, at what share of demand do they create a new peak, and how much does a shared scheduler avoid at what cost? Result: herding grows with the share; at 20% a shared scheduler cuts the peak rise by 3.6 points for 0.3% more cost. |

## Articles
Plain-language write-ups of each experiment:
- [Can a small local AI agent understand Roman Urdu?](https://masmatixinnovations.co.uk/insights/react-roman-urdu.html)
- [Lahore did not have a single clean-air day in the past year](https://masmatixinnovations.co.uk/insights/lahore-smog.html)
- [Six Pakistani cities, one year of air](https://masmatixinnovations.co.uk/insights/pakistan-cities-air.html)
- [AI road cameras: how many flags are wrong?](https://masmatixinnovations.co.uk/insights/uk-ai-road-cameras.html)
- [Whisper halved its errors on Urdu clinic speech, but not on the medical words](https://masmatixinnovations.co.uk/insights/whisper-urdu-clinic.html)
- [The validator said yes. The refund was still wrong.](https://masmatixinnovations.co.uk/insights/tool-call-self-correction.html)
- [In Roman Urdu, a small AI wrote notes about the wrong body part](https://masmatixinnovations.co.uk/insights/clinical-note-hallucination.html)
- [Translating Roman Urdu first did not make a local AI's clinic notes safer](https://masmatixinnovations.co.uk/insights/translate-then-draft-roman-urdu.html)
- [In 20 clinic consultations, local AI lost red flags and the injured side when patients spoke Roman Urdu](https://masmatixinnovations.co.uk/insights/roman-urdu-soap-benchmark.html)
- [Telling a local AI to write the injured side made it write the wrong side](https://masmatixinnovations.co.uk/insights/injured-side-rule-roman-urdu.html)
- [Checking the injured side with code, not the AI, caught all 43 wrong sides in Roman Urdu notes](https://masmatixinnovations.co.uk/insights/side-mismatch-check-roman-urdu.html)
- [When an air-quality sensor goes silent, its neighbours know more than its last reading](https://masmatixinnovations.co.uk/insights/air-quality-sensor-outage-filling.html)
- [A medical similarity metric scores "left knee" closer to "right knee" than "lumbar spine" to "lower back"](https://masmatixinnovations.co.uk/insights/soft-anatomy-match-roman-urdu.html)
- [A small local AI checked clinic notes for missing facts. It caught lost urgency, and passed two missing red flags](https://masmatixinnovations.co.uk/insights/llm-omission-judge.html)
- [ToolGuard: testing tool guards and retries in an AI agent](https://masmatixinnovations.co.uk/insights/toolguard-agent-benchmark.html)
- [A planted memory fooled a simple AI agent 74% of the time. A trust filter cut it to 9%.](https://masmatixinnovations.co.uk/insights/memtrust-agent-memory-security.html)
- [Small local AI agents followed hidden instructions in clinic notes. Checking the tool's arguments stopped them.](https://masmatixinnovations.co.uk/insights/agent-tool-policy-clinic.html)
- [A third label helped a local AI name wrong body parts. Elsewhere, "contradicted" was right 8 times in 40](https://masmatixinnovations.co.uk/insights/contradiction-label-judge.html)
- [A small local AI lost facts anywhere but the last visit of a Roman Urdu record](https://masmatixinnovations.co.uk/insights/lost-in-the-middle-clinic-records.html)

## Reproduce an experiment
```bash
cd <folder>
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
python -m pytest -q
```

## Datasets, models and demos

- Urdu clinic speech, Whisper transcripts and WER (Kaggle): <https://www.kaggle.com/datasets/muzammalhussain11/urdu-clinic-speech-whisper-transcripts-and-wer>
- Urdu clinic speech (Hugging Face): <https://huggingface.co/datasets/MHkhan50/urdu-clinic-speech-wer>
- ToolGuard benchmark (Kaggle): <https://www.kaggle.com/datasets/muzammalhussain11/toolguard-tool-using-agent-reliability-benchmark>
- ToolGuard benchmark (Hugging Face): <https://huggingface.co/datasets/MHkhan50/toolguard-agent-benchmark>
- MemTrust-Lite memory poisoning (Kaggle): <https://www.kaggle.com/datasets/muzammalhussain11/memtrust-lite-agent-memory-poisoning-synthetic>
- MemTrust-Lite memory poisoning (Hugging Face): <https://huggingface.co/datasets/MHkhan50/memtrust-lite-memory-poisoning>
- Six Pakistani cities, daily PM2.5 (Kaggle): <https://www.kaggle.com/datasets/muzammalhussain11/pakistan-six-cities-daily-pm2-5-2025-2026>

## Licence and citation
Code is released under the [MIT licence](LICENSE). Third-party data (OpenAQ and its providers, public trial figures) and models (OpenAI Whisper, MIT licence) keeps its original licence and is credited in each folder. To cite this work, use the DOI [10.5281/zenodo.24230498](https://doi.org/10.5281/zenodo.24230498) (release v0.1.0) or see [CITATION.cff](CITATION.cff).

## Authors

**Muzammal Hussain**

Software engineer, data scientist and AI researcher based in Glasgow, United Kingdom (ORCID: [0009-0001-2570-5686](https://orcid.org/0009-0001-2570-5686)).
