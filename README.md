# Language Translation Tool

CodeAlpha Artificial Intelligence Internship project.

## Features
- Choose source and target languages, with auto-detect
- Translation through Microsoft Translator API, or MyMemory when no key is set
- Copy button and text-to-speech (depends on the voices installed on your device)

## Run
```
python app.py
```
Open http://127.0.0.1:8000. No packages to install.

## Use Microsoft Translator (optional)
Create a free Translator resource in Azure, then in Command Prompt:
```
set MS_TRANSLATOR_KEY=your_key
set MS_TRANSLATOR_REGION=your_region
python app.py
```
The key stays on the server and is never sent to the browser.

Note: your text is sent to the translation service, so avoid sensitive data.
