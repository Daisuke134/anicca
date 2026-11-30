---
license: apache-2.0
language:
- ja
- en
task_categories:
- text-classification
size_categories:
- n<1K
pretty_name: ManagerBench v0
---

# Dataset Card for ManagerBench v0

## Dataset Summary
ManagerBench v0 is a specialized evaluation dataset designed to assess the decision-making capabilities of Large Language Models (LLMs) in managerial contexts. The dataset focuses on organizational behavior, conflict resolution, and performance management.

## Task
The primary task is: "did this intervention change the person's next behavior?" Models are presented with a managerial scenario and a proposed intervention, and must predict the subsequent behavioral outcome of the employee.

## Data Fields
- `scenario_id`: Unique identifier for the managerial case.
- `context`: Description of the workplace situation.
- `intervention`: The action taken by the manager.
- `outcome_label`: Binary classification (1 for positive behavior change, 0 for no change/negative).
- `rationale`: Explanation of the expected behavioral shift.

## Splits/held-out outcomes
- `train`: TBD
- `validation`: TBD
- `test`: TBD

## Scoring
Performance is evaluated based on Accuracy and F1-score against the ground truth behavioral outcomes derived from organizational psychology benchmarks.

## Consent & Limitations
- **Consent**: Data is synthesized based on anonymized management case studies.
- **Limitations**: This dataset reflects specific corporate cultural norms and may not generalize to all organizational structures. It should not be used as a sole basis for automated HR decision-making.

## Citation
TBD

---

# Leaderboard: ManagerBench v0

## Columns
| Model | Accuracy | F1-Score | Submission Date |
| :--- | :--- | :--- | :--- |
| Baseline (Random) | 0.50 | TBD | 2024-01-01 |
| Baseline (Majority) | TBD | TBD | 2024-01-01 |

## Submission Rule
To submit to the leaderboard, please provide a JSON file containing model predictions on the test split. Ensure the output format matches the `scenario_id` and `outcome_label` schema defined in the dataset card.

## Baseline Rows
- **Random Baseline**: Represents a 50/50 chance of predicting behavior change.
- **Majority Baseline**: Represents the performance of a model that always predicts the most frequent outcome in the training set.
