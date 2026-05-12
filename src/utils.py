import logging
import os
import joblib

def get_logger(name="MonsoonSmart"):
    logger = logging.getLogger(name)
    if not logger.handlers:
        logger.setLevel(logging.INFO)
        ch = logging.StreamHandler()
        formatter = logging.Formatter('%(asctime)s - %(name)s - %(levelname)s - %(message)s')
        ch.setFormatter(formatter)
        logger.addHandler(ch)
    return logger

def save_model(model, filepath):
    joblib.dump(model, filepath)

def load_model(filepath):
    if os.path.exists(filepath):
        return joblib.load(filepath)
    return None
