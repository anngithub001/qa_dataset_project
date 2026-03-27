"""
Setup file for qa_dataset_generator library
"""

from setuptools import setup, find_packages

# Read long description from README if it exists
try:
    with open("README.md", "r", encoding="utf-8") as fh:
        long_description = fh.read()
except FileNotFoundError:
    long_description = "A Python library for generating high-quality Question-Answer datasets from PDF documents using LLM APIs."

setup(
    name="qa-dataset-generator",
    version="0.1.0",
    author="Your Name",
    author_email="your.email@example.com",
    description="Generate high-quality QA datasets from PDF documents using LLM APIs",
    long_description=long_description,
    long_description_content_type="text/markdown",
    url="https://github.com/yourusername/qa-dataset-generator",
    packages=find_packages(),
    classifiers=[
        "Development Status :: 3 - Alpha",
        "Intended Audience :: Developers",
        "Topic :: Software Development :: Libraries :: Python Modules",
        "Topic :: Scientific/Engineering :: Artificial Intelligence",
        "License :: OSI Approved :: MIT License",
        "Programming Language :: Python :: 3",
        "Programming Language :: Python :: 3.8",
        "Programming Language :: Python :: 3.9",
        "Programming Language :: Python :: 3.10",
        "Programming Language :: Python :: 3.11",
    ],
    python_requires=">=3.8",
    install_requires=[
        "groq>=1.0.0",
        "openai>=1.0.0",
        "google-generativeai>=0.8.0",
        "sentence-transformers>=2.2.0",
        "scikit-learn>=1.0.0",
        "numpy>=1.21.0",
        "unstructured[pdf]>=0.10.0",
        "transformers>=4.30.0",
        "torch>=2.0.0",
        "sentencepiece>=0.1.99",
        "spacy>=3.4.0",
        "tiktoken>=0.5.0",
        "tqdm>=4.65.0",
        "accelerate>=0.20.0",
        "pandas>=1.5.0",
        "openpyxl>=3.1.0",
    ],
    extras_require={
        "dev": [
            "pytest>=7.0.0",
            "black>=23.0.0",
            "flake8>=6.0.0",
        ],
    },
    entry_points={
        "console_scripts": [
            "qa-generate=qa_dataset_generator.cli:main",
        ],
    },
)
