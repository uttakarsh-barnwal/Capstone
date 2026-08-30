"""
Unit test package for speech_nlp_engine.
"""

import sys
import os

# Automatically ensure 'nlp' directory is in Python path for test execution
NLP_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if NLP_DIR not in sys.path:
    sys.path.insert(0, NLP_DIR)
