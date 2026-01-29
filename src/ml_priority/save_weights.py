"""Generate and save LSTM weights (random init OK for demo). Run once: python -m src.ml_priority.save_weights"""

import sys
import os
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "../..")))
from src.ml_priority.lstm_priority import LSTMPriority, save_pretrained_weights, get_weights_path

model = LSTMPriority()
save_pretrained_weights(model)
print("Saved to", get_weights_path())
