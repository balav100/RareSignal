# RareSignal · Understanding operating costs in rare-event detection

I built RareSignal to examine a maintenance problem: identifying likely truck air pressure system failures without sending too many vehicles for unnecessary inspections.

The app compares supervised Random Forest with Isolation Forest, One-Class SVM and a bottleneck autoencoder. Each operating point is calibrated on a validation partition. The workspace shows the corresponding precision, recall, missed failures, false alerts and benchmark cost on the official Scania test set.

On 16,000 held-out records, the Random Forest achieved 0.759 average precision. With the cost threshold selected from validation scores, it detected 360 of 375 failures and raised 699 false alerts. These are historical benchmark results.

GitHub destination · https://github.com/balav100/RareSignal

Public application · Pending hosting and smoke tests.

#RareEventDetection #MachineLearning #AnomalyDetection #MLOps #PredictiveMaintenance
