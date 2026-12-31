# Week 1 -- Review 2 (Thursday)

## Project Title

**SmartAgri -- ML-Based Crop, Fertilizer and Yield Prediction System**

## 1. Progress Overview

During this review period, further work was carried out on understanding
the technical requirements and preparing the SmartAgri project for
implementation. The three prediction modules were examined in detail,
their data requirements were identified, and the overall application
workflow was planned.

## 2. Work Completed

### 2.1 Detailed Module Analysis

Studied the purpose, expected inputs, and outputs of each module: -
**Crop Recommendation:** Plans to recommend suitable crops using soil
nutrients and weather conditions. - **Fertilizer Recommendation:** Plans
to suggest suitable fertilizers based on crop details and soil nutrient
information. - **Crop Yield Prediction:** Plans to estimate crop
production using relevant agricultural and historical data.

Also identified how the three modules will be presented separately in
the application while sharing a common dashboard.

### 2.2 Dataset and Input Requirement Analysis

-   Prepared an initial list of input parameters, including Nitrogen
    (N), Phosphorus (P), Potassium (K), soil pH, temperature, humidity,
    and rainfall.
-   Identified the expected prediction output for each module.
-   Reviewed the importance of selecting datasets that match the input
    requirements of each module.
-   Considered dataset columns, data types, units, missing values,
    duplicate records, and inconsistent entries.
-   Planned to compare and verify datasets before using them for model
    training.

### 2.3 Machine Learning Research

-   Studied the basic concepts and working of Random Forest, Decision
    Tree, and K-Nearest Neighbors (KNN).
-   Reviewed the difference between classification and regression and
    how each relates to the planned prediction tasks.
-   Considered the need to split data into training and testing sets.
-   Identified evaluation measures such as accuracy for classification
    and suitable error metrics for yield prediction.
-   Planned to compare model performance before deciding which model is
    most appropriate for each module.

### 2.4 Application Workflow and Architecture Planning

Prepared the initial workflow of the proposed system: 1. The user opens
the SmartAgri application. 2. The user selects Crop Recommendation,
Fertilizer Recommendation, or Yield Prediction. 3. The user enters the
required agricultural details through a form. 4. The frontend sends the
information to the backend API. 5. The backend validates the inputs and
passes them to the relevant trained model. 6. The model generates a
prediction. 7. The result is sent back to the frontend and displayed to
the user.

Also reviewed the responsibilities of the frontend, backend, Machine
Learning component, and database.

### 2.5 User Interface and Functional Planning

-   Identified the need for a simple home page and dashboard to access
    all three modules.
-   Planned separate input forms for each prediction task.
-   Considered clear result displays so users can understand the
    recommendations.
-   Identified input validation and helpful error messages as important
    requirements.
-   Reviewed the planned prediction history and report features.

### 2.6 Technology Stack Review

Reviewed the role of the selected technologies: - **React.js:** User
interface and interactive forms. - **Python:** Data processing and
Machine Learning development. - **FastAPI:** Backend services and
communication between the frontend and models. - **Scikit-learn:** Model
building, training, and evaluation. - **Pandas and NumPy:** Dataset
handling and numerical operations. - **SQLite:** Storage of application
records and prediction history.

### 2.7 Development and Repository Planning

-   Reviewed the GitHub repository as the central place to maintain
    project code and documentation.
-   Planned to keep frontend, backend, dataset, and model-related files
    organized separately.
-   Identified the need to document setup steps and project progress.
-   Prepared a task sequence for dataset collection, preprocessing,
    model development, and integration.

## 3. Deliverables and Outcomes

-   Analysed the functions and expected outputs of all three prediction
    modules.
-   Prepared an initial list of input features for the prediction tasks.
-   Researched candidate algorithms and model evaluation methods.
-   Outlined the end-to-end application workflow.
-   Reviewed frontend, backend, database, and Machine Learning
    responsibilities.
-   Identified basic interface, validation, and prediction-history
    requirements.
-   Prepared the development steps for the next phase.

## 4. Challenges and Considerations

-   Each module may require a different dataset and set of input
    features.
-   Agricultural data may contain missing, duplicated, or inconsistent
    records.
-   Model performance needs to be tested using suitable evaluation
    methods.
-   The application must validate user inputs before sending them to
    prediction models.
-   The frontend and backend must exchange data in a consistent format.

## 5. Plan for the Next Week

-   Collect and inspect suitable datasets for the three modules.
-   Understand dataset columns, features, target values, and data types.
-   Perform data cleaning and preprocessing.
-   Carry out exploratory data analysis using tables and visualizations.
-   Prepare training and testing datasets.
-   Begin developing and evaluating baseline Machine Learning models.

## Conclusion

Week 1 -- Review 2 focused on strengthening the technical plan for
SmartAgri. The modules, input requirements, candidate algorithms,
application workflow, interface requirements, and technology
responsibilities were examined in greater detail. The work completed
during this review provides a structured plan for moving into dataset
preparation and initial model development.
