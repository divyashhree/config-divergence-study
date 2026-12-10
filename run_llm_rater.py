#!/usr/bin/env python
"""Run LLM rater and validation."""
from src.labeling.llm_rater import run_llm_rater, validate_llm_against_history
from pathlib import Path
import pandas as pd
import json
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

llm_task_path = Path('data/labels/llm_task.json')
history_labels_path = Path('data/labels/history_labels.csv')
output_dir = Path('data/labels')

logger.info('Running LLM rater...')
result = run_llm_rater(llm_task_path, output_dir)
logger.info(f'LLM completed: {len(result["labels"])} labels')

logger.info('Loading history labels...')
history_df = pd.read_csv(history_labels_path)
logger.info(f'History labels: {len(history_df)} items')

logger.info('Validating...')
validation = validate_llm_against_history(result['labels'], history_df, output_dir)
print(json.dumps(validation, indent=2))
