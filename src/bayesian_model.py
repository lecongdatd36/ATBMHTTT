"""Pure conjugate Bayesian regression; local numeric priors are assumptions."""
from statistics import NormalDist
import numpy as np

PRIOR_MEAN = np.array([22., -.1])
PRIOR_COV = np.diag([4., .04])
NOISE_VAR = .25


def posterior(observations, price_ref, prior_mean=PRIOR_MEAN, prior_cov=PRIOR_COV, noise_var=NOISE_VAR):
    if not np.isfinite(price_ref) or not np.isfinite(noise_var) or noise_var <= 0:
        raise ValueError('Reference and positive noise variance must be finite')
    m, s = np.asarray(prior_mean,float), np.asarray(prior_cov,float)
    if m.shape != (2,) or s.shape != (2,2) or not np.isfinite(m).all() or not np.isfinite(s).all():
        raise ValueError('Invalid prior dimensions or values')
    if not np.allclose(s,s.T) or np.linalg.eigvalsh(s).min() <= 0:
        raise ValueError('Prior covariance must be symmetric positive definite')
    if not observations:
        return m.copy(), s.copy()
    values = np.array([[o['price'],o['temperature']] for o in observations],float)
    if not np.isfinite(values).all():
        raise ValueError('Observations must be finite')
    x = np.column_stack([np.ones(len(values)),values[:,0]-price_ref])
    precision = np.linalg.solve(s,np.eye(2))
    sn = np.linalg.solve(precision + x.T@x/noise_var,np.eye(2))
    mn = sn @ (precision@m + x.T@values[:,1]/noise_var)
    return mn, (sn+sn.T)/2


def predict_distribution(mean, covariance, prices, price_ref, noise_var=NOISE_VAR, confidence=.99):
    prices = np.atleast_1d(np.asarray(prices,float))
    if not np.isfinite(prices).all() or not 0 < confidence < 1 or noise_var <= 0:
        raise ValueError('Invalid prediction inputs')
    x = np.column_stack([np.ones(len(prices)),prices-price_ref])
    y = x@mean
    mean_var = np.einsum('ij,jk,ik->i',x,covariance,x)
    z = NormalDist().inv_cdf((1+confidence)/2)
    mean_sd = np.sqrt(np.maximum(0,mean_var))
    pred_sd = np.sqrt(np.maximum(0,mean_var)+noise_var)
    return dict(mean=y,mean_sd=mean_sd,predictive_sd=pred_sd,
                credible_low=y-z*mean_sd,credible_high=y+z*mean_sd,
                predictive_low=y-z*pred_sd,predictive_high=y+z*pred_sd)


def uncenter(mean, covariance, price_ref):
    a = np.array([[1.,-price_ref],[0.,1.]])
    return a@mean, a@covariance@a.T
