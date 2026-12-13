# SOP-07 Health score (synthetic)

*Synthetic example document written for this project. It is not an operator procedure.*

The health score is a number between 0 and 1 that shows how far an engine's recent sensor behaviour has
moved away from the healthy first quarter of the training engines' lives. 0 means it looks like a healthy
engine and 1 means it looks very unlike one. It is built from an isolation forest and an autoencoder
reconstruction error, both fitted only on healthy data.

A health score of 0.7 or higher raises a watch alert, even when the predicted RUL is still large. It is a
separate signal from the RUL prediction: a high score with a long RUL means "look at this engine", not
"remove this engine". Removal decisions follow the p10 RUL thresholds in SOP-01 and SOP-02.