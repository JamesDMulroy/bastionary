# ADR-0017: Analytics

## Summary

We have identified that various services such as PostHog, Plausible and Statsig will be used in the project for analytics, data collectionประก and reporting. However, there are concerns regarding privacy, security, and cost. This ADR aims to document the decision making process and the selected solution.

## Decision

Based on the analysis, we decided to use PostHog as the primary analytics solution. The decision was made after considering the following factors:

### PostHog

*   **Privacy**: PostHog has a strong focus on user privacy and has implemented various features to ensure data protection. It has a data anonymization feature that allows users to keep sensitive data anonymous, and it also provides a feature to store data in a way that makes it impossible to identify individual users.
*   **Security**: PostHog has a strong focus on security and has implemented various features to ensure data protection. It has a feature to encrypt data in transit and at rest, and it also has a feature to control access to sensitive data.
*   **Cost**: PostHog has a relatively low cost compared to other analytics solutions. It also has a free plan that allows for limited data collection and reporting.

### Plausible

*   **Privacy**: Plausible has a strong focus on user privacy and has implemented various features to ensure data protection. It has a feature to store data in a way that makes it impossible to identify individual users.
*   **Security**: Plausible has a strong focus on security and has implemented various features to ensure data protection. It has a feature to encrypt data in transit and at rest.
*   **Cost**: Plausible has a relatively high cost compared to other analytics solutions.

### Statsig

*   **Privacy**: Statsig has a strong focus on user privacy and has implemented various features to ensure data protection. It has a feature to store data in a way that makes it impossible to identify individual users.
*   **Security**: Statsig has a strong focus on security and has implemented various features to ensure data protection. It has a feature to encrypt data in transit and at rest.
*   **Cost**: Statsig has a relatively high cost compared to other analytics solutions.

## Recommendation

Based on the analysis, we recommend using PostHog as the primary analytics solution. The low cost and strong focus on privacy and security make it the best fit for our project.

## Rationale

*   The main concerns regarding analytics solutions are privacy and security. PostHog addresses these concerns with its strong focus on data protection and encryption features.
*   Cost is also an important factor in our decision. PostHog has a relatively low cost compared to other analytics solutions, making it more cost-effective for our project.
*   The free plan offered by PostHog allows for limited data collection and reporting, making it an attractive option for our project.

## Implementation

The implementation of PostHog will be done by the following steps:

1.  **Installation**: PostHog will be installed on our server using the provided instructions.
2.  **Configuration**: We will configure PostHog to collect data and store it in a way that makes it impossible to identify individual users.
3.  **Data protection**: We will use PostHog's data protection features to ensure that data is encrypted and stored in a secure way.
4.  **Data reporting**: We will use PostHog's reporting features to generate reports and insights on our data.

## Alternatives

If PostHog proves to not be the best fit for our project, we will consider using Plausible or Statsig. However, based on the analysis, we do not think that it is necessary to considerประก these alternatives.
