"""Mock HTS optimiser demo — synthetic data only, no employer code/data."""
from .optimizer import GaussianProcess, expected_improvement, pca_2d, run_optimisation
from .simulator import Simulator, Well, plate, true_response

__version__ = "0.1.0"
__all__ = ["GaussianProcess", "Simulator", "Well", "expected_improvement",
           "pca_2d", "plate", "run_optimisation", "true_response"]
