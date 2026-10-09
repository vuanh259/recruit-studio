# External benchmark datasets

Downloaded on 2026-10-08. The source files used by this benchmark and dataset cards are stored under `eval/datasets/external/` and excluded from Git. The CV `train.parquet` was downloaded but removed locally on 2026-10-08 because this benchmark uses only validation and test. The SHA-256 values below match the Hugging Face repository file OIDs at the recorded revisions.

| Dataset | Revision | Local file | Rows | SHA-256 | License |
| --- | --- | --- | ---: | --- | --- |
| [tinixai/vietnamese-job-descriptions](https://huggingface.co/datasets/tinixai/vietnamese-job-descriptions) | `679c3a17347ff6ce769d9bf510c122a087493cf6` | `external/tinixai_vietnamese_job_descriptions/data.parquet` | 606,878 | `4d5e11b58490edc40900386986de71e844cd9f0f3a5fc714418747f66462f834` | CC BY-NC 4.0 |
| [sukhrobnurali/resume-parsing-vision](https://huggingface.co/datasets/sukhrobnurali/resume-parsing-vision) | `3c254be39d45f69c6e20bfb325b4e6ccb3b5e393` | Not retained locally (`train.parquet`) | 850 | `5db69921e519d1d8e19ccd886ba4d66840387a97d541c24c3532d7190436efec` | CC BY 4.0 |
| Same as above | Same as above | `external/sukhrobnurali_resume_parsing_vision/validation.parquet` | 75 | `1c4530974eb3d4dbd7acfef80846ee879e41f3916d12f60f6fcba9318ba7fbcc` | CC BY 4.0 |
| Same as above | Same as above | `external/sukhrobnurali_resume_parsing_vision/test.parquet` | 75 | `a0db52f0e72274764f675d4937887ef22ed4398f53aa1291c254538bed55b739` | CC BY 4.0 |

The JD dataset provides one `train` split. Its `job_position` field describes seniority or organizational position, so it must not be used as a career-role label for CV–JD matching. The resume dataset provides synthetic CVs with `ground_truth` JSON and `resume_text`; its original splits are retained. The dataset cards and CV datasheet are available alongside the Parquet files.
