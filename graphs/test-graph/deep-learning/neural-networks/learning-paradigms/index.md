Learning paradigms group the major families of machine learning by how models acquire knowledge from data.

## Supervised learning

The model is trained on labelled pairs $(x, y)$ and learns a mapping $f: x \mapsto y$. Loss is computed against the known label. Examples: classification, regression.

## Unsupervised learning

No labels. The model discovers structure — clusters, density, latent representations — from unlabelled data alone. Examples: k-means, autoencoders, PCA.

## Reinforcement learning

An agent interacts with an environment, receives scalar rewards, and learns a policy that maximises cumulative reward. No labelled dataset; feedback is delayed and sparse.

## Self-supervised learning

A form of unsupervised learning where pseudo-labels are generated from the data itself (e.g. predict the next token, predict a masked patch). Powers modern LLMs and vision transformers.
