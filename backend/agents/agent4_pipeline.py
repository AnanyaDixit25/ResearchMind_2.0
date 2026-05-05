"""
Agent 4 — Pipeline Agent
Recommends ML pipeline: models, datasets, metrics, and workflow
based on the paper's topic and category.
"""

import sys
sys.path.insert(0, ".")

from typing import List
import re

# ── Pipeline Knowledge Base ───────────────────────────────────────────────────
# Maps task types to complete ML pipelines
PIPELINE_KB = {
    "image_classification": {
        "task": "Image Classification",
        "description": "Classify images into predefined categories",
        "models": [
            {"name": "ResNet-50", "type": "CNN", "notes": "Strong baseline, well understood"},
            {"name": "ViT-B/16", "type": "Transformer", "notes": "SOTA on ImageNet"},
            {"name": "EfficientNet-B4", "type": "CNN", "notes": "Best accuracy/compute tradeoff"},
            {"name": "ConvNeXt-B", "type": "Hybrid", "notes": "Modern CNN competitive with ViT"},
        ],
        "datasets": [
            {"name": "ImageNet-1K", "size": "1.2M images", "classes": "1000"},
            {"name": "CIFAR-100", "size": "60K images", "classes": "100"},
            {"name": "Oxford-IIIT Pet", "size": "7.4K images", "classes": "37"},
        ],
        "metrics": ["Top-1 Accuracy", "Top-5 Accuracy", "F1-Score", "AUC-ROC"],
        "pipeline_steps": [
            {"id": "1", "name": "Data Collection", "desc": "Gather labeled image dataset", "type": "data"},
            {"id": "2", "name": "Preprocessing", "desc": "Resize, normalize, augment images", "type": "process"},
            {"id": "3", "name": "Model Selection", "desc": "Choose backbone architecture", "type": "model"},
            {"id": "4", "name": "Transfer Learning", "desc": "Fine-tune pretrained weights", "type": "train"},
            {"id": "5", "name": "Training", "desc": "Train with cross-entropy loss", "type": "train"},
            {"id": "6", "name": "Evaluation", "desc": "Measure Top-1/Top-5 accuracy", "type": "eval"},
            {"id": "7", "name": "Error Analysis", "desc": "Analyze confusion matrix", "type": "eval"},
        ]
    },
    "object_detection": {
        "task": "Object Detection",
        "description": "Detect and localize objects in images with bounding boxes",
        "models": [
            {"name": "YOLOv8", "type": "One-stage", "notes": "Fastest inference, great for real-time"},
            {"name": "DINO", "type": "Transformer", "notes": "SOTA detection accuracy"},
            {"name": "Faster R-CNN", "type": "Two-stage", "notes": "Strong baseline with good accuracy"},
            {"name": "DETR", "type": "Transformer", "notes": "End-to-end detection, no NMS needed"},
        ],
        "datasets": [
            {"name": "COCO 2017", "size": "118K images", "classes": "80"},
            {"name": "Pascal VOC", "size": "11K images", "classes": "20"},
            {"name": "Open Images V7", "size": "9M images", "classes": "600"},
        ],
        "metrics": ["mAP@0.5", "mAP@0.5:0.95", "FPS", "Precision", "Recall"],
        "pipeline_steps": [
            {"id": "1", "name": "Data Collection", "desc": "Collect images with bounding box annotations", "type": "data"},
            {"id": "2", "name": "Annotation", "desc": "Label objects with bounding boxes", "type": "data"},
            {"id": "3", "name": "Augmentation", "desc": "Random crop, flip, mosaic augmentation", "type": "process"},
            {"id": "4", "name": "Backbone", "desc": "Feature extraction with CNN/Transformer", "type": "model"},
            {"id": "5", "name": "Neck", "desc": "FPN for multi-scale feature fusion", "type": "model"},
            {"id": "6", "name": "Head", "desc": "Prediction of boxes and classes", "type": "model"},
            {"id": "7", "name": "Training", "desc": "Train with detection loss", "type": "train"},
            {"id": "8", "name": "Evaluation", "desc": "Compute mAP on test set", "type": "eval"},
        ]
    },
    "text_classification": {
        "task": "Text Classification",
        "description": "Classify text into predefined categories",
        "models": [
            {"name": "BERT-base", "type": "Transformer", "notes": "Strong general baseline"},
            {"name": "RoBERTa-large", "type": "Transformer", "notes": "Better than BERT on most tasks"},
            {"name": "DeBERTa-v3", "type": "Transformer", "notes": "Current SOTA on GLUE"},
            {"name": "DistilBERT", "type": "Transformer", "notes": "2x faster, 95% of BERT performance"},
        ],
        "datasets": [
            {"name": "SST-2", "size": "67K sentences", "classes": "2"},
            {"name": "AG News", "size": "120K articles", "classes": "4"},
            {"name": "IMDb", "size": "50K reviews", "classes": "2"},
        ],
        "metrics": ["Accuracy", "F1-Score", "Precision", "Recall", "Matthews Correlation"],
        "pipeline_steps": [
            {"id": "1", "name": "Data Collection", "desc": "Gather labeled text dataset", "type": "data"},
            {"id": "2", "name": "Tokenization", "desc": "Convert text to token IDs", "type": "process"},
            {"id": "3", "name": "Pretrained Model", "desc": "Load BERT/RoBERTa weights", "type": "model"},
            {"id": "4", "name": "Classification Head", "desc": "Add linear layer on [CLS] token", "type": "model"},
            {"id": "5", "name": "Fine-tuning", "desc": "Train with cross-entropy loss", "type": "train"},
            {"id": "6", "name": "Evaluation", "desc": "Measure accuracy and F1 on test set", "type": "eval"},
        ]
    },
    "machine_translation": {
        "task": "Machine Translation",
        "description": "Translate text from one language to another",
        "models": [
            {"name": "Transformer (Vaswani)", "type": "Seq2Seq", "notes": "Original architecture, still strong"},
            {"name": "mBART-50", "type": "Multilingual", "notes": "Supports 50 languages"},
            {"name": "NLLB-200", "type": "Multilingual", "notes": "Meta's 200-language model"},
            {"name": "Helsinki-NLP models", "type": "Seq2Seq", "notes": "Lightweight bilingual models"},
        ],
        "datasets": [
            {"name": "WMT14 En-De", "size": "4.5M pairs", "classes": "—"},
            {"name": "WMT17 En-Zh", "size": "20M pairs", "classes": "—"},
            {"name": "FLORES-200", "size": "200 languages", "classes": "—"},
        ],
        "metrics": ["BLEU", "chrF", "COMET", "TER", "ROUGE-L"],
        "pipeline_steps": [
            {"id": "1", "name": "Data Collection", "desc": "Gather parallel sentence pairs", "type": "data"},
            {"id": "2", "name": "Preprocessing", "desc": "Clean, tokenize, apply BPE", "type": "process"},
            {"id": "3", "name": "Encoder", "desc": "Encode source language", "type": "model"},
            {"id": "4", "name": "Decoder", "desc": "Autoregressively decode target", "type": "model"},
            {"id": "5", "name": "Training", "desc": "Optimize with label-smoothed CE loss", "type": "train"},
            {"id": "6", "name": "Beam Search", "desc": "Decode with beam size 4-8", "type": "process"},
            {"id": "7", "name": "Evaluation", "desc": "Compute BLEU and COMET scores", "type": "eval"},
        ]
    },
    "language_modeling": {
        "task": "Language Modeling",
        "description": "Model the probability distribution of text sequences",
        "models": [
            {"name": "GPT-2", "type": "Causal LM", "notes": "Good baseline for generation"},
            {"name": "LLaMA-2-7B", "type": "Causal LM", "notes": "Open source, strong performance"},
            {"name": "Mistral-7B", "type": "Causal LM", "notes": "Efficient, outperforms LLaMA-2"},
            {"name": "BERT", "type": "Masked LM", "notes": "Bidirectional, good for understanding"},
        ],
        "datasets": [
            {"name": "The Pile", "size": "825 GB text", "classes": "—"},
            {"name": "C4", "size": "750 GB text", "classes": "—"},
            {"name": "WikiText-103", "size": "103M tokens", "classes": "—"},
        ],
        "metrics": ["Perplexity", "BPC (Bits per Character)", "BLEU", "Accuracy"],
        "pipeline_steps": [
            {"id": "1", "name": "Data Collection", "desc": "Gather large text corpus", "type": "data"},
            {"id": "2", "name": "Tokenization", "desc": "Train BPE/WordPiece tokenizer", "type": "process"},
            {"id": "3", "name": "Architecture", "desc": "Define transformer layers, heads, dims", "type": "model"},
            {"id": "4", "name": "Pretraining", "desc": "Train on next-token prediction", "type": "train"},
            {"id": "5", "name": "Fine-tuning", "desc": "Adapt to downstream tasks", "type": "train"},
            {"id": "6", "name": "Evaluation", "desc": "Measure perplexity on held-out set", "type": "eval"},
        ]
    },
    "semantic_segmentation": {
        "task": "Semantic Segmentation",
        "description": "Assign a class label to every pixel in an image",
        "models": [
            {"name": "SegFormer-B5", "type": "Transformer", "notes": "SOTA efficiency and accuracy"},
            {"name": "Mask2Former", "type": "Transformer", "notes": "Universal segmentation model"},
            {"name": "DeepLab-v3+", "type": "CNN", "notes": "Strong CNN baseline with atrous conv"},
            {"name": "SAM", "type": "Foundation", "notes": "Meta's Segment Anything Model"},
        ],
        "datasets": [
            {"name": "ADE20K", "size": "25K images", "classes": "150"},
            {"name": "Cityscapes", "size": "5K images", "classes": "19"},
            {"name": "COCO-Stuff", "size": "164K images", "classes": "171"},
        ],
        "metrics": ["mIoU", "Pixel Accuracy", "Frequency-Weighted IoU", "FPS"],
        "pipeline_steps": [
            {"id": "1", "name": "Data Collection", "desc": "Gather pixel-annotated images", "type": "data"},
            {"id": "2", "name": "Augmentation", "desc": "Random crop, flip, color jitter", "type": "process"},
            {"id": "3", "name": "Encoder", "desc": "Extract multi-scale features", "type": "model"},
            {"id": "4", "name": "Decoder", "desc": "Upsample to original resolution", "type": "model"},
            {"id": "5", "name": "Training", "desc": "Optimize with cross-entropy + dice loss", "type": "train"},
            {"id": "6", "name": "Evaluation", "desc": "Compute mIoU on validation set", "type": "eval"},
        ]
    },
    "reinforcement_learning": {
        "task": "Reinforcement Learning",
        "description": "Train agents to maximize cumulative reward through interaction",
        "models": [
            {"name": "PPO", "type": "Policy Gradient", "notes": "Most stable, widely used"},
            {"name": "SAC", "type": "Actor-Critic", "notes": "Best for continuous action spaces"},
            {"name": "DQN", "type": "Value-Based", "notes": "Classic discrete action baseline"},
            {"name": "TD3", "type": "Actor-Critic", "notes": "Addresses overestimation in SAC"},
        ],
        "datasets": [
            {"name": "OpenAI Gym", "size": "Classic envs", "classes": "—"},
            {"name": "MuJoCo", "size": "Physics simulation", "classes": "—"},
            {"name": "Atari 57", "size": "57 games", "classes": "—"},
        ],
        "metrics": ["Cumulative Reward", "Episode Length", "Sample Efficiency", "Win Rate"],
        "pipeline_steps": [
            {"id": "1", "name": "Environment Setup", "desc": "Define state, action, reward spaces", "type": "data"},
            {"id": "2", "name": "Policy Network", "desc": "Neural network to map states to actions", "type": "model"},
            {"id": "3", "name": "Value Network", "desc": "Estimate expected cumulative reward", "type": "model"},
            {"id": "4", "name": "Exploration", "desc": "Balance explore vs exploit", "type": "train"},
            {"id": "5", "name": "Training Loop", "desc": "Collect rollouts, compute advantages, update", "type": "train"},
            {"id": "6", "name": "Evaluation", "desc": "Run policy in env without exploration", "type": "eval"},
        ]
    },
    "graph_learning": {
        "task": "Graph Neural Networks",
        "description": "Learn representations from graph-structured data",
        "models": [
            {"name": "GCN", "type": "Spectral", "notes": "Classic baseline for node classification"},
            {"name": "GAT", "type": "Attention", "notes": "Attention-weighted neighborhood aggregation"},
            {"name": "GraphSAGE", "type": "Inductive", "notes": "Scales to large graphs"},
            {"name": "Graph Transformer", "type": "Transformer", "notes": "Global attention on graphs"},
        ],
        "datasets": [
            {"name": "OGB-arxiv", "size": "169K nodes", "classes": "40"},
            {"name": "Cora", "size": "2.7K nodes", "classes": "7"},
            {"name": "ZINC", "size": "250K molecules", "classes": "—"},
        ],
        "metrics": ["Node Accuracy", "Link AUC", "Graph MAE", "F1-Score"],
        "pipeline_steps": [
            {"id": "1", "name": "Graph Construction", "desc": "Build adjacency matrix and node features", "type": "data"},
            {"id": "2", "name": "Preprocessing", "desc": "Normalize features, split train/val/test", "type": "process"},
            {"id": "3", "name": "Message Passing", "desc": "Aggregate neighbor representations", "type": "model"},
            {"id": "4", "name": "Readout", "desc": "Pool node embeddings for graph tasks", "type": "model"},
            {"id": "5", "name": "Training", "desc": "Optimize task-specific loss", "type": "train"},
            {"id": "6", "name": "Evaluation", "desc": "Measure on held-out test nodes/graphs", "type": "eval"},
        ]
    },
    "generative": {
        "task": "Generative Modeling",
        "description": "Learn to generate new data samples from a distribution",
        "models": [
            {"name": "Stable Diffusion", "type": "Diffusion", "notes": "SOTA image generation"},
            {"name": "DDPM", "type": "Diffusion", "notes": "Original denoising diffusion model"},
            {"name": "StyleGAN3", "type": "GAN", "notes": "High-fidelity image synthesis"},
            {"name": "VAE", "type": "Variational", "notes": "Latent space learning baseline"},
        ],
        "datasets": [
            {"name": "FFHQ", "size": "70K faces", "classes": "—"},
            {"name": "LAION-5B", "size": "5B image-text pairs", "classes": "—"},
            {"name": "CelebA-HQ", "size": "30K faces", "classes": "—"},
        ],
        "metrics": ["FID", "IS (Inception Score)", "CLIP Score", "LPIPS", "SSIM"],
        "pipeline_steps": [
            {"id": "1", "name": "Data Collection", "desc": "Large-scale dataset of target domain", "type": "data"},
            {"id": "2", "name": "Preprocessing", "desc": "Resize, normalize, compute CLIP embeddings", "type": "process"},
            {"id": "3", "name": "Encoder/Prior", "desc": "Learn latent representation", "type": "model"},
            {"id": "4", "name": "Generator/Decoder", "desc": "Generate samples from latent space", "type": "model"},
            {"id": "5", "name": "Training", "desc": "Optimize generation objective", "type": "train"},
            {"id": "6", "name": "Sampling", "desc": "Generate diverse samples", "type": "process"},
            {"id": "7", "name": "Evaluation", "desc": "Compute FID and human evaluation", "type": "eval"},
        ]
    },
    "default": {
        "task": "Machine Learning Pipeline",
        "description": "General ML research pipeline",
        "models": [
            {"name": "Transformer", "type": "Attention", "notes": "State-of-the-art across domains"},
            {"name": "ResNet", "type": "CNN", "notes": "Strong visual backbone"},
            {"name": "BERT", "type": "Language", "notes": "Pretrained language understanding"},
            {"name": "MLP-Mixer", "type": "MLP", "notes": "Simple but competitive baseline"},
        ],
        "datasets": [
            {"name": "Domain-specific dataset", "size": "Varies", "classes": "—"},
            {"name": "Publicly available benchmark", "size": "Varies", "classes": "—"},
        ],
        "metrics": ["Accuracy", "F1-Score", "AUC-ROC", "MSE/MAE"],
        "pipeline_steps": [
            {"id": "1", "name": "Problem Definition", "desc": "Define task, inputs, and outputs", "type": "data"},
            {"id": "2", "name": "Data Collection", "desc": "Gather and label training data", "type": "data"},
            {"id": "3", "name": "Preprocessing", "desc": "Clean, normalize, split data", "type": "process"},
            {"id": "4", "name": "Model Design", "desc": "Choose and configure architecture", "type": "model"},
            {"id": "5", "name": "Training", "desc": "Optimize model with appropriate loss", "type": "train"},
            {"id": "6", "name": "Validation", "desc": "Tune hyperparameters on val set", "type": "eval"},
            {"id": "7", "name": "Testing", "desc": "Final evaluation on held-out test set", "type": "eval"},
        ]
    }
}


def classify_task(title: str, abstract: str, category: str) -> str:
    """Classify paper into a task type using keyword matching."""
    text = (title + " " + abstract + " " + category).lower()

    rules = [
        (["image classification", "visual recognition", "imagenet", "cifar"], "image_classification"),
        (["object detection", "bounding box", "yolo", "faster rcnn", "detr", "anchor"], "object_detection"),
        (["segmentation", "pixel", "semantic seg", "instance seg", "panoptic"], "semantic_segmentation"),
        (["machine translation", "neural machine translation", "nmt", "bleu", "translation"], "machine_translation"),
        (["language model", "text generation", "gpt", "llm", "autoregressive", "causal lm", "pretraining"], "language_modeling"),
        (["text classification", "sentiment", "natural language inference", "nli", "document classification"], "text_classification"),
        (["reinforcement learning", "reward", "policy", "agent", "environment", "markov", "q-learning", "ppo", "sac"], "reinforcement_learning"),
        (["graph neural", "gnn", "node classification", "link prediction", "graph convolution", "message passing"], "graph_learning"),
        (["generative", "diffusion", "gan", "vae", "image generation", "image synthesis", "denoising"], "generative"),
    ]

    scores = {}
    for keywords, task_type in rules:
        score = sum(1 for kw in keywords if kw in text)
        if score > 0:
            scores[task_type] = score

    if not scores:
        return "default"

    return max(scores, key=scores.get)


async def run_pipeline_agent(
    arxiv_id: str,
    title: str,
    abstract: str,
    category: str = ""
) -> dict:
    """Full Pipeline Agent — classifies task and returns pipeline."""

    print(f"[Agent 4] Running for paper: {arxiv_id}")

    task_type = classify_task(title, abstract, category)
    pipeline = PIPELINE_KB.get(task_type, PIPELINE_KB["default"])

    print(f"[Agent 4] Classified as: {pipeline['task']}")

    return {
        "arxiv_id": arxiv_id,
        "task_type": task_type,
        "task_name": pipeline["task"],
        "task_description": pipeline["description"],
        "recommended_models": pipeline["models"],
        "recommended_datasets": pipeline["datasets"],
        "evaluation_metrics": pipeline["metrics"],
        "pipeline_steps": pipeline["pipeline_steps"],
    }