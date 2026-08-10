import json
import os

cells = [
    {
        "cell_type": "markdown",
        "metadata": {},
        "source": [
            "# Phase 1 \u2014 Setting up the Training Pipeline\n",
            "\n",
            "## Notebook 1: Baseline Evaluation\n",
            "This notebook evaluates the **untuned Qwen 3 4B Instruct** model on our validation set. By doing this *before* fine-tuning, we establish a robust benchmark to compare against later."
        ]
    },
    {
        "cell_type": "markdown",
        "metadata": {},
        "source": [
            "### Cell 1: Install Dependencies\n",
            "We install the optimized Unsloth library along with our ML tools."
        ]
    },
    {
        "cell_type": "code",
        "execution_count": None,
        "metadata": {},
        "outputs": [],
        "source": [
            "# Installation commands for Unsloth and ML tools\n",
            "# !pip install --upgrade --no-cache-dir unsloth unsloth_zoo\n",
            "# !pip install torch transformers datasets trl peft matplotlib seaborn pandas scikit-learn"
        ]
    },
    {
        "cell_type": "markdown",
        "metadata": {},
        "source": [
            "### Cell 2: Imports\n",
            "Every import corresponds to a specific stage in the pipeline (Dataset -> Tokenizer -> Model -> Eval)."
        ]
    },
    {
        "cell_type": "code",
        "execution_count": None,
        "metadata": {},
        "outputs": [],
        "source": [
            "import json\n",
            "import os\n",
            "import pandas as pd\n",
            "import matplotlib.pyplot as plt\n",
            "import seaborn as sns\n",
            "from datasets import load_dataset\n",
            "from unsloth import FastLanguageModel\n",
            "import torch\n",
            "import re\n",
            "from sklearn.metrics import accuracy_score, precision_score, recall_score, f1_score, confusion_matrix\n",
            "from tqdm.notebook import tqdm\n",
            "\n",
            "torch.manual_seed(42)"
        ]
    },
    {
        "cell_type": "markdown",
        "metadata": {},
        "source": [
            "### Cell 3: Load Validation Dataset\n",
            "Using `datasets.load_dataset` instead of standard lists to efficiently support batching, tokenization, and processing."
        ]
    },
    {
        "cell_type": "code",
        "execution_count": None,
        "metadata": {},
        "outputs": [],
        "source": [
            "# Load validation dataset from local JSONL file\n",
            "val_dataset = load_dataset(\"json\", data_files=\"../data/final/val_dataset.jsonl\", split=\"train\")\n",
            "print(f\"Loaded {len(val_dataset)} validation samples.\")"
        ]
    },
    {
        "cell_type": "markdown",
        "metadata": {},
        "source": [
            "### Cell 4: Load Untuned Qwen\n",
            "Using Unsloth's `FastLanguageModel` replaces dozens of lines of standard Transformers code. It handles quantization, loading, and memory optimizations efficiently."
        ]
    },
    {
        "cell_type": "code",
        "execution_count": None,
        "metadata": {},
        "outputs": [],
        "source": [
            "max_seq_length = 2048\n",
            "dtype = None # None for auto detection. Float16 for Tesla T4, V100, Bfloat16 for Ampere+\n",
            "load_in_4bit = True # Use 4bit quantization to reduce memory usage\n",
            "model_name = \"unsloth/Qwen3-4B-Instruct\"\n",
            "\n",
            "# Unsloth handles all the complexity internally\n",
            "model, tokenizer = FastLanguageModel.from_pretrained(\n",
            "    model_name = model_name,\n",
            "    max_seq_length = max_seq_length,\n",
            "    dtype = dtype,\n",
            "    load_in_4bit = load_in_4bit,\n",
            ")\n",
            "\n",
            "# Enable native 2x faster inference and set to eval mode\n",
            "FastLanguageModel.for_inference(model)\n",
            "model.eval()"
        ]
    },
    {
        "cell_type": "markdown",
        "metadata": {},
        "source": [
            "### Cell 5: Prompt Builder\n",
            "We reuse the **same chat template** that the dataset uses. This ensures the model sees the exact same formatting during evaluation as it will during training."
        ]
    },
    {
        "cell_type": "code",
        "execution_count": None,
        "metadata": {},
        "outputs": [],
        "source": [
            "def build_prompt(example):\n",
            "    messages = example['messages']\n",
            "    \n",
            "    # Filter to only system and user messages (discard assistant response for inference)\n",
            "    prompt_messages = [m for m in messages if m['role'] in ['system', 'user']]\n",
            "    \n",
            "    # Apply tokenizer's chat template\n",
            "    text = tokenizer.apply_chat_template(\n",
            "        prompt_messages,\n",
            "        tokenize=False,\n",
            "        add_generation_prompt=True\n",
            "    )\n",
            "    \n",
            "    # Extract the true label for evaluation\n",
            "    true_label = next(m['content'] for m in messages if m['role'] == 'assistant')\n",
            "    \n",
            "    return {\"prompt\": text, \"true_label\": true_label}\n",
            "\n",
            "# Map over the dataset\n",
            "val_dataset = val_dataset.map(build_prompt)"
        ]
    },
    {
        "cell_type": "markdown",
        "metadata": {},
        "source": [
            "### Cell 6: Prediction Function\n",
            "Classification should be deterministic, so we set `temperature=0.0` and `do_sample=False`. We also wrap in `torch.inference_mode()`."
        ]
    },
    {
        "cell_type": "code",
        "execution_count": None,
        "metadata": {},
        "outputs": [],
        "source": [
            "def predict(prompt):\n",
            "    # Tokenize\n",
            "    inputs = tokenizer([prompt], return_tensors=\"pt\").to(\"cuda\")\n",
            "    \n",
            "    # Generate\n",
            "    with torch.inference_mode():\n",
            "        outputs = model.generate(\n",
            "            **inputs, \n",
            "            max_new_tokens=512, \n",
            "            temperature=0.0,\n",
            "            do_sample=False,\n",
            "            pad_token_id=tokenizer.eos_token_id\n",
            "        )\n",
            "    \n",
            "    # Decode and extract the new generated text only\n",
            "    input_len = inputs[\"input_ids\"].shape[1]\n",
            "    raw_generated_text = tokenizer.decode(outputs[0][input_len:], skip_special_tokens=False)\n",
            "    \n",
            "    # Handle reasoning models that output <think>...</think> blocks\n",
            "    parsed_text = raw_generated_text\n",
            "    if \"</think>\" in parsed_text:\n",
            "        parsed_text = parsed_text.split(\"</think>\")[-1]\n",
            "    \n",
            "    # Remove other special tokens if any remain (e.g., <|im_end|>)\n",
            "    parsed_text = parsed_text.replace(\"<|im_end|>\", \"\").strip()\n",
            "    \n",
            "    # Normalize prediction: take first line, strip trailing punctuation\n",
            "    parsed_text = parsed_text.split(\"\\n\")[0].strip(\".\")\n",
            "    \n",
            "    # Strip common prefixes like '**Category:** ' or 'Category: '\n",
            "    parsed_text = re.sub(r\"^\\**Category:\\**\\s*\", \"\", parsed_text, flags=re.IGNORECASE).strip()\n",
            "    parsed_text = parsed_text.strip(\"*\")\n",
            "    \n",
            "    return parsed_text, raw_generated_text"
        ]
    },
    {
        "cell_type": "markdown",
        "metadata": {},
        "source": [
            "### Cell 7: Loop over Validation Set\n",
            "We loop over the validation set to gather all predictions."
        ]
    },
    {
        "cell_type": "code",
        "execution_count": None,
        "metadata": {},
        "outputs": [],
        "source": [
            "predictions = []\n",
            "raw_predictions = []\n",
            "true_labels = []\n",
            "\n",
            "for item in tqdm(val_dataset, desc=\"Evaluating validation set\"):\n",
            "    prompt = item[\"prompt\"]\n",
            "    true_label = item[\"true_label\"]\n",
            "    \n",
            "    parsed_pred, raw_pred = predict(prompt)\n",
            "    \n",
            "    predictions.append(parsed_pred)\n",
            "    raw_predictions.append(raw_pred)\n",
            "    true_labels.append(true_label)"
        ]
    },
    {
        "cell_type": "markdown",
        "metadata": {},
        "source": [
            "### Cell 8: Metrics\n",
            "We compute accuracy, precision, recall, macro F1, and plot the confusion matrix automatically using `sklearn.metrics`."
        ]
    },
    {
        "cell_type": "code",
        "execution_count": None,
        "metadata": {},
        "outputs": [],
        "source": [
            "accuracy = accuracy_score(true_labels, predictions)\n",
            "macro_f1 = f1_score(true_labels, predictions, average='macro')\n",
            "precision = precision_score(true_labels, predictions, average='macro', zero_division=0)\n",
            "recall = recall_score(true_labels, predictions, average='macro', zero_division=0)\n",
            "\n",
            "metrics = {\n",
            "    \"accuracy\": accuracy,\n",
            "    \"macro_f1\": macro_f1,\n",
            "    \"macro_precision\": precision,\n",
            "    \"macro_recall\": recall\n",
            "}\n",
            "\n",
            "print(\"=== Untuned Model Performance ===\")\n",
            "for k, v in metrics.items():\n",
            "    print(f\"{k}: {v:.4f}\")\n",
            "\n",
            "os.makedirs('eval_results/baseline', exist_ok=True)\n",
            "\n",
            "# Plot Confusion Matrix using a defined set of categories\n",
            "expected_categories = [\"Academic\", \"Finance\", \"Job/Work\", \"Shopping\", \"Social\", \"Updates\"]\n",
            "cm = confusion_matrix(true_labels, predictions, labels=expected_categories)\n",
            "\n",
            "plt.figure(figsize=(10,8))\n",
            "sns.heatmap(cm, annot=True, fmt='d', cmap='Blues', xticklabels=expected_categories, yticklabels=expected_categories)\n",
            "plt.xlabel('Predicted')\n",
            "plt.ylabel('True')\n",
            "plt.title('Baseline Confusion Matrix')\n",
            "\n",
            "plt.savefig('eval_results/baseline/confusion_matrix.png')\n",
            "plt.show()"
        ]
    },
    {
        "cell_type": "markdown",
        "metadata": {},
        "source": [
            "### Cell 9: Output Format Check & Hallucination Rate\n",
            "We verify how often the model generated a valid category versus hallucinating."
        ]
    },
    {
        "cell_type": "code",
        "execution_count": None,
        "metadata": {},
        "outputs": [],
        "source": [
            "valid_categories = set(expected_categories)\n",
            "\n",
            "valid_format_count = sum(1 for p in predictions if p in valid_categories)\n",
            "format_accuracy = valid_format_count / len(predictions)\n",
            "\n",
            "hallucination_rate = 1.0 - format_accuracy\n",
            "\n",
            "metrics[\"output_format_accuracy\"] = format_accuracy\n",
            "metrics[\"hallucination_rate\"] = hallucination_rate\n",
            "\n",
            "print(f\"Output Format Accuracy: {format_accuracy:.4f} ({valid_format_count}/{len(predictions)})\")\n",
            "print(f\"Hallucination Rate: {hallucination_rate:.4f}\")\n"
        ]
    },
    {
        "cell_type": "markdown",
        "metadata": {},
        "source": [
            "### Cell 10: Save Everything\n",
            "We output `config.json`, `metrics.json`, `predictions.csv` for baseline comparison, and `error_analysis.csv` to study misclassifications."
        ]
    },
    {
        "cell_type": "code",
        "execution_count": None,
        "metadata": {},
        "outputs": [],
        "source": [
            "# Save config for reproducibility\n",
            "config = {\n",
            "    \"model\": model_name,\n",
            "    \"temperature\": 0.0,\n",
            "    \"max_new_tokens\": 10,\n",
            "    \"quantization\": \"4bit\",\n",
            "    \"dataset\": \"val_dataset.jsonl\",\n",
            "    \"seed\": 42\n",
            "}\n",
            "with open('eval_results/baseline/config.json', 'w') as f:\n",
            "    json.dump(config, f, indent=4)\n",
            "\n",
            "# Save metrics\n",
            "with open('eval_results/baseline/metrics.json', 'w') as f:\n",
            "    json.dump(metrics, f, indent=4)\n",
            "\n",
            "df = pd.DataFrame({\n",
            "    'prompt': val_dataset['prompt'],\n",
            "    'true_label': true_labels,\n",
            "    'prediction': predictions,\n",
            "    'raw_prediction': raw_predictions\n",
            "})\n",
            "\n",
            "df.to_csv('eval_results/baseline/predictions.csv', index=False)\n",
            "\n",
            "errors_df = df[df['true_label'] != df['prediction']].copy()\n",
            "print(f\"Total Misclassified: {len(errors_df)}\")\n",
            "\n",
            "errors_df.to_csv('eval_results/baseline/error_analysis.csv', index=False)\n",
            "errors_df.head()"
        ]
    }
]

notebook = {
    "cells": cells,
    "metadata": {
        "kernelspec": {
            "display_name": "Python 3",
            "language": "python",
            "name": "python3"
        }
    },
    "nbformat": 4,
    "nbformat_minor": 4
}

output_dir = os.path.join(os.path.dirname(__file__), '..', 'notebooks')
os.makedirs(output_dir, exist_ok=True)
with open(os.path.join(output_dir, '1_baseline_evaluation.ipynb'), 'w', encoding='utf-8') as f:
    json.dump(notebook, f, indent=2)

print("Created updated 1_baseline_evaluation.ipynb successfully!")
