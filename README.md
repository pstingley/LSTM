```markdown
# LSTM Text Generator & GitHub Repo Utility

**Author:** Patrick Stingley

Welcome! This repository demonstrates two practical Python scripts:

1. **LSTM.py**: A text-generating neural network based on an LSTM (Long Short-Term Memory) architecture trained on a Project Gutenberg novel.
2. **create_github_repo.py**: A utility for automating the setup, large-file scanning, and GitHub publishing of your repository, including auto-generating a README using OpenAI.

---

## Table of Contents

- [Project Overview](#project-overview)
- [Components](#components)
  - [LSTM.py](#lstm.py)
  - [create_github_repo.py](#creategithubrepopy)
- [How To Use](#how-to-use)
  - [Text Generation (LSTM.py)](#text-generation-lstmpy)
  - [GitHub Repo Setup (create_github_repo.py)](#github-repo-setup-creategithubrepopy)
- [File Summaries](#file-summaries)
- [License](#license)

---

## Project Overview

This repository explores two core ideas:

- **Natural Language Text Generation**: Using an LSTM neural network, the project trains a model to predict and generate English text, based on a chosen Project Gutenberg novel.
- **Automated Repository Publishing**: Offers a robust script to bootstrap a new project onto GitHub, taking care of package installations, authentication, large-file checks, and README generation using AI.

---

## Components

### `LSTM.py`

A Python script that:

- Downloads a public domain English novel from Project Gutenberg.
- Preprocesses the text to build a word-level vocabulary and training sequences.
- Defines and trains a PyTorch LSTM model to predict words in context.
- Interacts with the user to generate short, "continuation" texts based on a starting word.

### `create_github_repo.py`

A Python automation utility that:

- Ensures all prerequisites (Python packages, OpenAI key, GitHub CLI) are installed and configured.
- Scans for large files and updates `.gitignore` to prevent overly large commits.
- Auto-generates a professional README via OpenAI's API.
- Initializes a local git repo and, with your confirmation, publishes it to GitHub.

---

## How To Use

### Text Generation (`LSTM.py`)

1. **Requirements**:  
   - Python 3.x  
   - Packages: `torch`, `numpy`, `sklearn`, `requests`
2. **Running the Script**:  
   - Execute: `python LSTM.py`
   - The script will download a novel (default: "Pride and Prejudice" by Jane Austen), process the text, and train an LSTM model.
   - After training, you'll be prompted for a starting word for text generation.
   - It produces five short, AI-predicted continuations using the trained model.

**Note:** If the word you supply is not in the model’s vocabulary, a random known word will be used instead.

### GitHub Repo Setup (`create_github_repo.py`)

1. **Requirements**:
    - Python 3.x
    - GitHub CLI (`gh`)
    - OpenAI Python package and API key
2. **First-Time Setup**:
    - Ensure you have [GitHub CLI](https://cli.github.com/) installed and authenticated.
    - Set your OpenAI API key (the script will assist if you haven't).
3. **Usage**:
    - Run: `python create_github_repo.py`
    - The script will:
        - Ensure required tools are ready.
        - Warn or auto-ignore very large files.
        - Generate a README (like this one!) with AI.
        - Initialize git, commit files, and help you create/push the repo to GitHub.

---

## File Summaries

| File                  | Purpose/Overview |
|-----------------------|------------------|
| **LSTM.py**           | - Downloads, cleans, and vectorizes a novel.<br>- Builds and trains an LSTM using PyTorch.<br>- Generates short text continuations starting from a user-supplied word.<br>- Contains all model prep, training loops, and generation logic. |
| **create_github_repo.py** | - Bootstraps a project for GitHub publication.<br>- Checks/install Python/OpenAI pre-requisites.<br>- Handles GitHub CLI auth.<br>- Scans for large files, updates .gitignore.<br>- Generates a README with OpenAI.<br>- Initializes git and assists with GitHub repo creation.<br>- Includes detailed prompts and user-friendly checks. |

---

## License

This project is made available for educational purposes.  
Please consult individual file headers (if any) for specific license or attribution details.

---

_Questions? Contact Patrick Stingley._
```
