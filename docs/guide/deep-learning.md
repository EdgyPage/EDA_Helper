# Deep learning (out of the suite)

Level: Black Belt
Kind: Method
Runs as: `suite_models: deep_learning`
Source checked: yes

## What it is

Neural networks of many layers, each layer a weighted sum of the one before passed through a bend,
fitted by small steps down the slope of their misses. They are strong on images, sound and text.

## When the Toolbox runs or proposes it

Never: it is out of the suite. Naming it in the Run file's suite is refused, with what to run
instead. Done at scale, it needs software beyond the five the Toolbox may use (numpy, pandas,
SciPy, statsmodels and scikit-learn): scikit-learn's own small neural network says it isn't
meant for large work. It needs many settings tuned by hand (layers, sizes, steps, stopping),
and gives no coefficients to read. On tables of business data, gradient boosting, which always
runs, needs none of that.

## What it assumes, and how the Toolbox checks

Nothing is checked, since it never runs.

## Its effect size, and how to read it

None: it has no coefficients, and the suite gives it no scores.

## What it can't tell you

Anything in this Toolbox. Where it is used elsewhere, how a Predictor moves its predictions takes
other methods to read.

## Going further

On tables of mixed numbers and categories, tree ensembles such as gradient boosting have done
as well as neural networks or better in a published comparison across medium-sized tables (about
10,000 rows), with less tuning; the suite leaves neural networks out rather than add software
the computer you run the Toolbox on doesn't have.

## Sources

- Wikipedia, "Deep learning", en.wikipedia.org/wiki/Deep_learning: lead, neural networks of many
  layers, used in computer vision, speech and language; section "History", trained by gradient
  descent through backpropagation; section "Overview", hand-tuning is still needed.
- scikit-learn's user guide, "Neural network models (supervised)",
  scikit-learn.org/stable/modules/neural_networks_supervised.html: each layer a weighted sum of
  the one before through a non-linear function; its warning that this implementation is not
  meant for large-scale work; and the settings it needs tuned (neurons, layers, iterations).
- Wikipedia, "Gradient boosting", en.wikipedia.org/wiki/Gradient_boosting: lead, the ensemble of
  trees the suite runs instead.
- Grinsztajn, L., Oyallon, E. and Varoquaux, G. (2022). Why do tree-based models still
  outperform deep learning on tabular data? arXiv:2207.08815. Freely readable at
  arxiv.org/abs/2207.08815. Tree-based models stay ahead of deep learning on medium-sized
  tables (about 10,000 rows).
