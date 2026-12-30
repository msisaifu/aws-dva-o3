# Day 6: The ML lifecycle, SageMaker AI and MLOps

**Domain:** Fundamentals of AI and ML (20%)

A model is never finished. Somebody defines a goal, prepares data, trains, checks and deploys, and then watches the model, because the world changes. Today you learn the stages in order, the AWS service for each one, and MLOps, the habits that keep it all running.

## Objectives

- [ ] Put the stages of an ML pipeline in order and say what happens in each
- [ ] Name the two sources of models and the two ways to run them
- [ ] Match an AWS service or feature to each stage
- [ ] Recognise the data services: Glue, DataBrew, EMR, Lake Formation, Redshift and Data Exchange
- [ ] Explain MLOps, drift and re-training in plain words
- [ ] Say which SageMaker AI features are closed to new customers

## Core concepts

### The stages of an ML pipeline

Think of a bakery that wants to know how much bread to bake tomorrow.

| Stage | What happens | In the bakery |
| --- | --- | --- |
| **Business goal** | Decide what to improve and how to measure it | Throw away 20% less bread |
| **Data collection** | Bring the data together | Sales, weather, holidays |
| **Exploratory data analysis (EDA)** | Look at the data with charts to find patterns and problems | Saturdays are busy, and March is missing |
| **Pre-processing** | Clean the data and give it one format | Fill gaps, remove duplicates |
| **Feature engineering** | Choose or create the inputs that help the model | "Is it a holiday?" from the date |
| **Training** | The algorithm learns patterns from the data | Learn from two years of sales |
| **Tuning** | Try different training settings (**hyperparameters**) | Compare 20 training runs |
| **Evaluation** | Test with data that the model hasn't seen | Predict last month and compare |
| **Deployment** | Make the model available for predictions | A forecast every evening |
| **Monitoring** | Check that the results stay good | Compare forecast and sales each week |

A **feature** is one input of the model, such as the day of the week. A hyperparameter is a setting that people choose before training. The model learns its own values during training.

The stages form a loop, not a straight line:

```flow
**Business goal**, then the question that the model should answer
**Prepare the data**: collect, explore, clean, create features
**Build the model**: train, tune, evaluate
Good enough: **deploy** | Not good enough: back to the data or the training
**Monitor** the model in production
Quality drops: **re-train** with new data
```

### Where models come from

| Source | What it means | Choose it when |
| --- | --- | --- |
| **Open-source pre-trained model** | Somebody trained it and shares it. You use it as it is, or adapt it. | You want to start fast and pay little for training |
| **Custom model** | You train it on your own data. | Your problem or data is special, and you have the skills and budget |

Many pre-trained models, open or commercial, are offered through Amazon Bedrock and SageMaker JumpStart. Check the licence of an open-source model before you use it in a product.

### How models run in production

| | Managed API service | Self-hosted API |
| --- | --- | --- |
| Who runs the servers | AWS | You choose and manage the hosting |
| Example | Amazon Bedrock, Amazon Comprehend | Your model on a SageMaker AI endpoint, or on Amazon EC2 |
| Advantage | No infrastructure work, quick start | Control over the model, the hardware and the settings |
| Price | Often by use | Often by the hour that the instance runs |

SageMaker AI is in the middle: you choose the model and the instance type, and AWS runs the machines. Day 3 covers batch, real-time, asynchronous and serverless inference.

### SageMaker AI and other services by stage

**Amazon SageMaker AI** is a managed platform to build, train and deploy ML models. It was called Amazon SageMaker until December 2024. That name now stands for a wider platform for data, analytics and AI, and SageMaker AI is a part of it.

| Stage | AWS service or feature |
| --- | --- |
| Explore and prepare | **SageMaker Data Wrangler**, now part of SageMaker Canvas: prepare data with little code |
| Store features | **SageMaker Feature Store**: keep and share features for training and inference |
| Start from an existing model | **SageMaker JumpStart**: pre-trained models to deploy or adapt |
| Build without code | **SageMaker Canvas**: predictions for people who don't program |
| Train and tune | SageMaker AI training jobs, and **automatic model tuning** |
| Track experiments | **Managed MLflow** on SageMaker AI |
| Register and approve | **SageMaker Model Registry**: versions and approval status |
| Deploy | SageMaker AI endpoints and batch transform |
| Automate all steps | **SageMaker Pipelines** |
| Document | **SageMaker Model Cards** (Day 25) |

Three more services appear in the exam guide for this topic:

- **Amazon Bedrock**: use a foundation model through an API, so you skip most of the training.
- **Amazon Quick**: ask questions about your data, build dashboards and automate tasks. It grew out of Amazon QuickSight, and the documentation now also calls it AWS Quick. It helps to explore data and to show business results.
- **Kiro**: an AI-powered development environment. It helps developers to write the code around the model.

### Data services at recognition level

| Service | Remember it as |
| --- | --- |
| **AWS Glue** | Serverless data integration: find, move and transform data (ETL), with a data catalogue |
| **AWS Glue DataBrew** | Clean and prepare data **visually, without code** |
| **Amazon EMR** | Big data processing with open-source tools such as **Apache Spark** and Hadoop |
| **AWS Lake Formation** | **Permissions** for a data lake, down to columns and rows |
| **Amazon Redshift** | A **data warehouse** for analysis with SQL |
| **AWS Data Exchange** | Find and subscribe to **data from other companies** |

AWS has announced the end of AWS Data Exchange. It accepts no new subscribers after 15 January 2027, and support ends on 28 February 2028. The exam guide still lists it, so learn what it is for. For a new project, AWS recommends Data as a Service products on AWS Marketplace.

### MLOps

**MLOps** applies DevOps practices to machine learning. DevOps manages code. MLOps manages code, **data and models**. The exam guide names these ideas:

| Idea | In plain words |
| --- | --- |
| **Experimentation** | Try many versions, and record the data, settings and result of each |
| **Repeatable processes** | An automated pipeline does the same steps each time, so results can be reproduced |
| **Scalable systems** | The solution still works with more data, models and users |
| **Technical debt** | Shortcuts that cost you later, such as manual steps that only one person knows |
| **Production readiness** | Before release: tests, security, approval, monitoring and a way back |
| **Model monitoring** | Watch the quality of data and predictions, not only errors and speed |
| **Re-training** | Train again with fresh data, on a schedule or when quality drops |

A model can get worse although nobody changed it. This is **drift**:

- **Data drift**: the inputs change. The bakery opens near a school, and younger customers buy other things.
- **Concept drift**: the thing you predict changes its meaning or behaviour. After a new law, "fraud" looks different.

### What is closed to new customers

These SageMaker AI features stopped taking new customers in 2026. Existing customers can keep using them. Older courses teach them as the standard answer, so know what they do:

| Feature | What it does | AWS suggests or you can use |
| --- | --- | --- |
| **Model Monitor** | Finds drift and quality problems in production | Open-source monitoring solutions from AWS, MLflow and Amazon CloudWatch |
| **Clarify** | Finds bias and explains predictions | Open-source tools such as SHAP, which estimates how much each input influenced a prediction. For foundation models, Amazon Bedrock Evaluations. |
| **Ground Truth** | Labels training data with people | A labelling tool or partner of your choice |
| **Augmented AI (A2I)** | Sends uncertain predictions to a person | Your own review step |

Debugger and Role Manager are closed to new customers too. The exam guide's service list names SageMaker AI and JumpStart, and none of these features. Days 24 and 25 return to bias and explainability.

## Exam traps and keywords

| If you see | Think |
| --- | --- |
| "Charts to understand the data before training" | Exploratory data analysis |
| "Create a new input from existing columns" | Feature engineering |
| "Find the best hyperparameters" | Tuning |
| "Quality fell months after the release" | Drift: monitor and re-train |
| "Business users build predictions without code" | SageMaker Canvas |
| "Clean data visually without code" | AWS Glue DataBrew |
| "Apache Spark" | Amazon EMR |
| "Share features between teams" | SageMaker Feature Store |
| "Track model versions and approvals" | SageMaker Model Registry |

- **Trap: start with the algorithm.** The first stage is the business goal. Without it, nobody can say if the model is a success.
- **Trap: evaluation and monitoring are the same.** Evaluation happens before release, with test data. Monitoring happens after it, with real data.
- **Trap: fix drift with a bigger server.** Speed isn't the problem. The model needs current data.
- **Trap: Lake Formation processes data.** It controls who may see the data. Glue and EMR process it.

## Hands-on lab

This is a paper exercise. A supermarket chain wants to forecast the demand for 500 products in each shop, every night. The finance team must see the result.

- [ ] Draw the stages from the business goal to monitoring as boxes.
- [ ] Write one AWS service or feature beside each box.
- [ ] Draw an arrow from monitoring back to training, and write what starts it.
- [ ] Mark one step that you would do by hand today and that MLOps would automate.
- [ ] Compare your drawing with this model answer:

| Stage | Service | Reason |
| --- | --- | --- |
| Business goal | None | People decide: 10% fewer empty shelves |
| Collection | AWS Glue and Amazon S3 | Bring the sales of all shops together |
| Exploration and pre-processing | SageMaker Data Wrangler in Canvas, or DataBrew | Charts and cleaning without much code |
| Feature engineering | Feature Store | The same "holiday" feature for training and inference |
| Training and tuning | SageMaker AI with automatic model tuning | Managed training with many trials |
| Evaluation | MLflow and Model Registry | Compare runs, and approve the best version |
| Deployment | Batch transform | One large job each night, so no permanent endpoint |
| Monitoring | A scheduled comparison of forecast and sales, with an alarm in Amazon CloudWatch | Re-train when the error passes a limit |
| Business result | Amazon Quick | A dashboard for the finance team |

Other answers can be right too. Check that you can give a reason for each service.

## Flashcards

- What is the first stage of an ML project? :: The business goal, with a way to measure success.
- What is feature engineering? :: Choosing or creating the inputs that help the model to learn.
- What is a hyperparameter? :: A setting that people choose before training, unlike the values that the model learns.
- What is the difference between evaluation and monitoring? :: Evaluation tests the model before release. Monitoring watches it in production.
- What is data drift? :: The input data in production changes compared with the training data.
- What is the usual answer to drift? :: Re-train the model with recent data.
- Which service lets business users build predictions without code? :: Amazon SageMaker Canvas.
- Which feature stores model versions and their approval status? :: SageMaker Model Registry.
- Which service cleans data visually without code? :: AWS Glue DataBrew.
- Which service gives column and row permissions on a data lake? :: AWS Lake Formation.
- What does MLOps manage that DevOps usually doesn't? :: Data and models, in addition to code.
- Which SageMaker AI feature for detecting drift is closed to new customers? :: SageMaker Model Monitor.

## Sources

- [Exam guide: domain 1](https://docs.aws.amazon.com/aws-certification/latest/ai-practitioner-01/ai-practitioner-01-domain1.html)
- [Exam guide: in-scope services](https://docs.aws.amazon.com/aws-certification/latest/ai-practitioner-01/aif-01-in-scope-services.html)
- [Well-Architected ML lifecycle](https://docs.aws.amazon.com/wellarchitected/latest/machine-learning-lens/machine-learning-lifecycle.html)
- [ML Lens: monitoring](https://docs.aws.amazon.com/wellarchitected/latest/machine-learning-lens/monitoring.html)
- [Amazon SageMaker AI](https://docs.aws.amazon.com/sagemaker/latest/dg/whatis.html)
- [SageMaker AI features](https://docs.aws.amazon.com/sagemaker/latest/dg/whatis-features.html)
- [SageMaker Canvas](https://docs.aws.amazon.com/sagemaker/latest/dg/canvas.html)
- [SageMaker Data Wrangler](https://docs.aws.amazon.com/sagemaker/latest/dg/data-wrangler.html)
- [Automatic model tuning](https://docs.aws.amazon.com/sagemaker/latest/dg/automatic-model-tuning.html)
- [SageMaker Model Registry](https://docs.aws.amazon.com/sagemaker/latest/dg/model-registry.html)
- [Managed MLflow](https://docs.aws.amazon.com/sagemaker/latest/dg/mlflow.html)
- [Why use MLOps](https://docs.aws.amazon.com/sagemaker/latest/dg/sagemaker-projects-why.html)
- [Model Monitor availability change](https://docs.aws.amazon.com/sagemaker/latest/dg/model-monitor-availability-change.html)
- [Clarify availability change](https://docs.aws.amazon.com/sagemaker/latest/dg/clarify-availability-change.html)
- [AWS services in maintenance](https://docs.aws.amazon.com/general/latest/gr/maintenance_services.html)
- [AWS Data Exchange end of support](https://docs.aws.amazon.com/data-exchange/latest/userguide/data-exchange-end-of-support.html)
- [AWS Quick](https://docs.aws.amazon.com/quick/latest/userguide/what-is.html)
- [Kiro documentation](https://kiro.dev/docs/)
- [AWS Glue](https://docs.aws.amazon.com/glue/latest/dg/what-is-glue.html)
- [AWS Glue DataBrew](https://docs.aws.amazon.com/databrew/latest/dg/what-is.html)
- [Amazon EMR](https://docs.aws.amazon.com/emr/latest/ManagementGuide/emr-what-is-emr.html)
- [AWS Lake Formation](https://docs.aws.amazon.com/lake-formation/latest/dg/what-is-lake-formation.html)
- [Amazon Redshift](https://docs.aws.amazon.com/redshift/latest/mgmt/welcome.html)

## Question 1

**Domain:** Fundamentals of AI and ML
**Topic:** ML pipeline stages

A team wants to predict which customers will leave. From the date of the last purchase, a data scientist creates a new column called "days since last purchase", because it helps the model to learn.

Which stage of the ML pipeline is this?

- A. Feature engineering
- B. Data collection
- C. Hyperparameter tuning
- D. Model evaluation

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** Feature engineering creates useful inputs from existing data. Data collection brings raw data together, and here the data is already present. Tuning changes the settings of the training, not the columns. Evaluation measures a model that is already trained.

</details>

## Question 2

**Domain:** Fundamentals of AI and ML
**Topic:** Model monitoring and re-training

A model that predicts taxi demand worked well for a year. Then a new train line opened, and the predictions became less accurate. The code and the servers haven't changed, and response times are normal.

What should the company do?

- A. Move the model to a larger instance type
- B. Deploy the same model version in a second Region
- C. Re-train the model with recent data
- D. Return to the first version of the model

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** The world changed, so the patterns in the old training data no longer fit. This is drift, and training with recent data corrects it. A larger instance makes predictions faster, not better. A second Region improves availability only. The first version learned from even older data.

</details>

## Question 3

**Domain:** Fundamentals of AI and ML
**Topic:** SageMaker AI features

Business analysts at a retailer want to build their own sales predictions from spreadsheets. They can't write code and don't have ML experience.

Which AWS option meets this requirement?

- A. SageMaker Model Registry
- B. SageMaker Canvas
- C. Amazon EMR
- D. SageMaker Feature Store

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** SageMaker Canvas lets people build models and make predictions without code. Model Registry stores versions of models that already exist. Amazon EMR processes big data with tools such as Apache Spark and needs technical skills. Feature Store keeps features, but doesn't build a model.

</details>

## Question 4

**Domain:** Fundamentals of AI and ML
**Topic:** Running a model in production

A start-up wants to add text summaries to its app. It has no team to manage servers, and it wants to pay only for the requests that it makes.

Which approach fits BEST?

- A. Host an open-source model on Amazon EC2 instances
- B. Train a custom model and host it on its own hardware
- C. Deploy a model to a real-time SageMaker AI endpoint that runs all day
- D. Call a foundation model through the Amazon Bedrock API

<details>
<summary>Answer</summary>

**Answer:** D

**Explanation:** Amazon Bedrock is a managed API service, so there are no servers to manage, and on-demand use is paid by request size. Amazon EC2 instances must be managed by the start-up. Own hardware and custom training need the most money and skill. A real-time endpoint costs money for each hour that it runs, even without requests.

</details>

## Question 5

**Domain:** Fundamentals of AI and ML
**Topic:** MLOps

A data scientist trains each model by hand on a laptop. When the data scientist is on leave, nobody can repeat the steps or say which data was used for the model in production.

Which TWO practices solve these problems? (Select TWO.)

- A. Automate the steps from data preparation to evaluation in a pipeline
- B. Give the model more parameters
- C. Record the data version, settings and results of each training run
- D. Remove the evaluation stage to release models faster
- E. Keep the model on the laptop and make a weekly copy

<details>
<summary>Answer</summary>

**Answer:** A, C

**Explanation:** A pipeline makes the process repeatable by anyone, and tracked experiments show which data and settings produced each model. More parameters make a model larger, not reproducible. Without evaluation, bad models reach production. A copy of the laptop saves the file but doesn't document or automate the process.

</details>
