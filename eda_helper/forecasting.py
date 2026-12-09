"""Forecasting: a weekly measure carried forward, by ARIMA models and seasonal methods, each
with its interval."""

# The weeks forecast, by default, and the range an analyst may set.
HORIZON_WEEKS = 13
HORIZON_RANGE = (4, 52)
# The largest ARIMA orders (p, d, q) searched: autoregressive, differencing and moving
# average.
MOST_P = 2
MOST_D = 1
MOST_Q = 2
# The Fourier pairs (a sine and a cosine of the year each) that carry a yearly season.
FOURIER_PAIRS = 4
# The years of history the seasonal methods need.
SEASONAL_YEARS = 2
