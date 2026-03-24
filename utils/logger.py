"""
Logging configuration
"""

import os
import logging
from config.settings import ENABLE_INFERENCE_LOG, ENABLE_ACTIONS_LOG

def setup_loggers():
    """
    Setup inference and actions loggers
    
    Returns:
        tuple: (inference_logger, actions_logger)
    """
    os.makedirs('logs', exist_ok=True)
    
    # Inference logger
    inference_logger = logging.getLogger('inference_logger')
    inference_logger.setLevel(logging.INFO)
    
    if ENABLE_INFERENCE_LOG:
        inference_handler = logging.FileHandler('logs/inference.log')
        inference_handler.setFormatter(
            logging.Formatter('%(asctime)s - %(message)s', datefmt='%Y-%m-%d %H:%M:%S')
        )
        inference_logger.addHandler(inference_handler)
    
    inference_logger.propagate = False
    
    # Actions logger
    actions_logger = logging.getLogger('actions_logger')
    actions_logger.setLevel(logging.INFO)
    
    if ENABLE_ACTIONS_LOG:
        actions_handler = logging.FileHandler('logs/actions.log')
        actions_handler.setFormatter(
            logging.Formatter('%(asctime)s - %(message)s', datefmt='%Y-%m-%d %H:%M:%S')
        )
        actions_logger.addHandler(actions_handler)
    
    actions_logger.propagate = False
    
    return inference_logger, actions_logger