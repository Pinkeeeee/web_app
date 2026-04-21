import numpy as np
corr_X = np.load('doh_corr_X.npy')
print("Mean:", np.mean(corr_X, axis=0))
print("Std:", np.std(corr_X, axis=0))
