# OpenWords

Open review.html for the English demonstration. Open index.html in the source archive for the detailed bilingual evidence. Both run locally. Python 3.10+ with no third-party modules is enough for the scanner. Run python -B audit.py and then python -B verify.py. To scan another folder use python -B audit.py --folder "docs".

All original content in samples is credited to The Turing Way Community under CC BY 4.0. The pinned version and SHA-256 digests are recorded in manifest.json. See samples/LICENSE.md. The discussion in https://github.com/the-turing-way/the-turing-way/issues/4735 inspired this independent analysis. No upstream edits or approvals are claimed.

The scanner, fixed-sample review, rendering and tests were developed on 15 December 2026. OpenAI Codex assisted with design, drafting, implementation, testing, interpretation, English editorial suggestions and video production. English review notes require human confirmation. The page does not send data to an AI service. The checks use only Python standard library modules. The demonstration was assembled separately using Edge via Playwright, Pillow and PyAV. The packaged demo.py documents that build and expects the original local directory structure. No video tools are required to run the scanner.
