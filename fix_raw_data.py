import pandas as pd
import numpy as np

df = pd.read_csv('doh_corr_features.csv')
corr_X = df.to_numpy(dtype=np.float32)
np.save('doh_corr_X.npy', corr_X)
print("Saved raw doh_corr_X.npy, shape:", corr_X.shape)
