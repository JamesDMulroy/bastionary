**ADR 0009: ML Runtime (PyTorch/ONNX/Candle/server-sent)**

**Title:** ADR for Machine Learning Runtime

**Status:** Draft

**Status Reason:** Not yet implemented

**Author:** Jimmy

**Date:** 2023-02-20

**Purpose:**
This ADR describes a machine learning runtime system for PyTorch, ONNX, and Candle.

**Background:**
The current machine learning pipeline in our organization involves multiple components, including data ingestion, model training, and model serving. However, the process of deploying and serving models is often manual and error-prone. This ADR proposes a unified runtime system that can handle the serving and inference aspects of machine learning models.

**Goals:**

*   Provide a centralized platform for deploying and serving machine learning models
*   Support multiple model frameworks, including PyTorch and ONNX
*   Integrate with Candle for real-time feedback and monitoring

**Non-Goals:**

*   Model training and hyperparameter tuning
*   Data preprocessing and ingestion

**Design:**

*   The runtime system will be built using Python
*   Will use a microservice architecture for modularity and scalability
*   Will integrate with Candle for real-time feedback and monitoring

**API Documentation:**

No documentation provided yet.

**Known implementation of ADR:**

No known implementations of this ADR exist yet.

**Notes:**

No notes provided yet.
