# Day 12: VPC and private connectivity for developers

**Domain:** Security (26%)

Developers rarely design networks, and the exam doesn't ask you to. It asks why a function in a VPC suddenly times out, and how to reach an AWS service without the internet. Both come down to one question: which path does the packet take?

## Objectives

- [ ] Explain what makes a subnet public or private
- [ ] Compare security groups with network ACLs
- [ ] Say what changes when a Lambda function joins a VPC
- [ ] Choose between a gateway endpoint, an interface endpoint and a NAT gateway
- [ ] Trace the path from a function to DynamoDB, S3, Secrets Manager and Amazon Bedrock

## Core concepts

### Subnets and routes

A **VPC** is your private network in one Region. A **subnet** is a part of it in one Availability Zone. A **route table** decides where traffic goes next.

| | Public subnet | Private subnet |
| --- | --- | --- |
| Route to the internet | To an **internet gateway** | None, or through a **NAT gateway** |
| Reached from the internet | Yes, if the resource has a public IP address and its security group allows it | No |
| Typical contents | Load balancers, NAT gateways | Functions, containers, databases |

The route makes the difference, not the name. A **NAT gateway** sits in a public subnet and lets private resources open connections **out**, never the other way. It costs money for each hour and each gigabyte.

### Security groups and network ACLs

| | Security group | Network ACL |
| --- | --- | --- |
| Protects | A network interface: instance, function, database | A whole subnet |
| State | **Stateful**: the reply is allowed automatically | **Stateless**: allow the reply yourself |
| Rules | Allow only | Allow and **deny** |
| Order | All rules together | Lowest number first, and the first match wins |
| Use it to | Say who may talk to whom | Block an address range |

A security group can name **another security group** as its source. For a database, allow port 5432 from the function's security group. That keeps working when addresses change.

### Lambda in a VPC

By default, a function runs in a network that AWS manages. It can reach the internet and public AWS endpoints, but **not** private resources in your VPC.

When you attach it to your VPC:

- Lambda creates network interfaces in the subnets that you choose. The role needs `ec2:CreateNetworkInterface` and related permissions, which **`AWSLambdaVPCAccessExecutionRole`** contains.
- The function can now reach private resources, such as an RDS database.
- All its traffic follows **your** routes. It **loses internet access**, unless there is a NAT gateway.
- A **public subnet doesn't help**: the function never gets a public IP address.

```flow
Does the function need a **private resource** in your VPC?
No: don't attach it | Yes: attach it to **private subnets** in at least 2 Availability Zones
Does it also call AWS services?
S3 or DynamoDB: **gateway endpoint** | Others: **interface endpoint**
Does it call an API on the internet?
Yes: **NAT gateway** | No: you're finished
```

### VPC endpoints

A VPC endpoint is a private door to an AWS service. No internet gateway, NAT gateway or public address is needed.

| | Gateway endpoint | Interface endpoint |
| --- | --- | --- |
| Services | **S3 and DynamoDB only** | Most services, including S3 and DynamoDB |
| How it works | An entry in the route table | A network interface with a private IP address, using **AWS PrivateLink** |
| Security group | None on the endpoint | Yes: allow HTTPS (443) from the callers |
| Cost | No additional charge | For each hour and gigabyte |
| From on-premises or a peered VPC | No | Yes |

- With **private DNS**, the normal service name leads to the interface endpoint, so your code doesn't change. The VPC needs DNS hostnames and DNS resolution turned on.
- An **endpoint policy** limits what may pass through the endpoint. It adds to IAM and doesn't replace it.
- With the condition `aws:SourceVpce`, a bucket policy accepts requests only through your endpoint.

**PrivateLink** also works for your own services: place a Network Load Balancer in front, and other VPCs connect without peering, even if their addresses overlap.

### Paths for common services

| The function calls | Best private path | Remember |
| --- | --- | --- |
| DynamoDB | Gateway endpoint | Add it to the route table of the function's subnets |
| S3 | Gateway endpoint | The same Region as the bucket |
| Secrets Manager | Interface endpoint `secretsmanager` | Its security group must allow 443 |
| Amazon Bedrock | Interface endpoint `bedrock-runtime` | `bedrock` alone is for managing models, not for calling them |
| A payment API on the internet | NAT gateway | An endpoint can't help here |

### When is an endpoint better than the public path?

Traffic to public AWS endpoints is encrypted with TLS either way. Choose a VPC endpoint when:

- a rule says that traffic must not use the public internet
- resources sit in private subnets, and a NAT gateway would exist only to reach AWS services
- much data goes to S3 or DynamoDB, because a gateway endpoint avoids the NAT gateway's charge for each gigabyte
- you want an endpoint policy or `aws:SourceVpce` as one more control

If the function isn't in a VPC and no rule requires private traffic, IAM and TLS are enough.

### Finding a timeout

A blocked network path shows up as a **timeout**. A missing permission shows up as **`AccessDenied`**. That tells you where to look first.

## Exam traps and keywords

| If you see | Think |
| --- | --- |
| "Function lost internet access after joining the VPC" | NAT gateway |
| "Reach S3 privately, at the lowest cost" | Gateway endpoint |
| "Reach Secrets Manager without the internet" | Interface endpoint (PrivateLink) |
| "Block one IP address" | Network ACL, because security groups can't deny |
| "Connection times out" | Route, security group or missing endpoint |
| "Bucket accessible only from the VPC" | Bucket policy with `aws:SourceVpce` |

- **Trap: put the function in a public subnet for internet access.** It gets no public IP address.
- **Trap: attach every function to a VPC for security.** Do it only to reach private resources.
- **Trap: a gateway endpoint works from on-premises.** It doesn't. Use an interface endpoint.
- **Trap: an endpoint gives permission.** The role still needs its IAM policy.

## Hands-on lab

**An interface endpoint costs money for each hour** and Availability Zone. Delete it on the same day. The gateway endpoint has no additional charge.

- [ ] On paper, draw a function in a private subnet. Add the paths to DynamoDB, S3 and Secrets Manager. Mark each route, endpoint and security group.
- [ ] Attach a small test function to two subnets of a VPC that has **no** NAT gateway. The function should list a DynamoDB table and read a secret, with a timeout of 10 seconds. Add `AWSLambdaVPCAccessExecutionRole` to its role.
- [ ] Invoke it. The first call hangs until the function times out.
- [ ] Add a gateway endpoint for DynamoDB, using your own IDs:

```bash
aws ec2 create-vpc-endpoint --vpc-id vpc-EXAMPLE \
  --vpc-endpoint-type Gateway \
  --service-name com.amazonaws.ap-southeast-2.dynamodb \
  --route-table-ids rtb-EXAMPLE
```

- [ ] Invoke it again. DynamoDB answers, and Secrets Manager still times out.
- [ ] Add an interface endpoint. The security group must allow port 443 from the function's security group:

```bash
aws ec2 create-vpc-endpoint --vpc-id vpc-EXAMPLE \
  --vpc-endpoint-type Interface \
  --service-name com.amazonaws.ap-southeast-2.secretsmanager \
  --subnet-ids subnet-EXAMPLE --security-group-ids sg-EXAMPLE \
  --private-dns-enabled
```

- [ ] Invoke it once more. Both calls work, and the code never changed.
- [ ] Write three sentences: when would you choose the endpoint, when the NAT gateway, and when no VPC at all?
- [ ] Clean up: delete **both endpoints first**, then the function, its role, log group, test table and secret. Lambda removes its network interfaces some minutes later. Then delete the security groups.

## Flashcards

- What makes a subnet public? :: A route to an internet gateway.
- Is a security group stateful or stateless? :: Stateful. Replies are allowed automatically.
- What can a network ACL do that a security group can't? :: Deny traffic.
- What does a function lose when you attach it to a VPC? :: Internet access, unless there is a NAT gateway.
- Does a public subnet give a function internet access? :: No. The function gets no public IP address.
- Which services have gateway endpoints? :: Amazon S3 and Amazon DynamoDB.
- What does a gateway endpoint cost? :: There is no additional charge.
- Which technology is behind interface endpoints? :: AWS PrivateLink.
- Which port must an interface endpoint's security group allow? :: 443, from the callers.
- Which endpoint do you need to call a model in Amazon Bedrock? :: `bedrock-runtime`
- What usually causes a timeout, rather than `AccessDenied`? :: A blocked network path.
- Which condition limits a bucket to one VPC endpoint? :: `aws:SourceVpce`

## Sources

- [Lambda in a VPC](https://docs.aws.amazon.com/lambda/latest/dg/configuration-vpc.html)
- [Internet access for functions in a VPC](https://docs.aws.amazon.com/lambda/latest/dg/configuration-vpc-internet.html)
- [Network ACL basics](https://docs.aws.amazon.com/vpc/latest/userguide/nacl-basics.html)
- [Gateway endpoints](https://docs.aws.amazon.com/vpc/latest/privatelink/gateway-endpoints.html)
- [Gateway endpoints for DynamoDB](https://docs.aws.amazon.com/vpc/latest/privatelink/vpc-endpoints-ddb.html)
- [Interface endpoints](https://docs.aws.amazon.com/vpc/latest/privatelink/create-interface-endpoint.html)
- [Endpoint policies](https://docs.aws.amazon.com/vpc/latest/privatelink/vpc-endpoints-access.html)
- [VPC endpoints for Amazon Bedrock](https://docs.aws.amazon.com/bedrock/latest/userguide/vpc-interface-endpoints.html)

## Question 1

**Domain:** Troubleshooting and Optimization
**Topic:** Lambda in a VPC

A developer attaches a Lambda function to a VPC to reach an Amazon RDS database. The database calls work, but calls to a public payment API now time out. The function is in private subnets, whose route table has only the local route.

What should the developer do?

- A. Move the function to a public subnet
- B. Add an internet gateway route to the private subnets
- C. Add a NAT gateway in a public subnet, and route the private subnets to it
- D. Add an interface VPC endpoint for the payment API

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** A NAT gateway gives private resources a way out. A function gets no public IP address, so a public subnet or a direct route to an internet gateway doesn't help. Interface endpoints lead to AWS services and to services offered through PrivateLink, not to any API on the internet.

</details>

## Question 2

**Domain:** Security
**Topic:** VPC endpoints

A function in private subnets transfers several terabytes to Amazon S3 each month through a NAT gateway. A new rule says that this traffic must not use the public internet. The bucket is in the same Region.

Which solution meets the rule at the LOWEST cost?

- A. A gateway endpoint for S3 in the subnets' route table
- B. An interface endpoint for S3 in each subnet
- C. A second NAT gateway in another Availability Zone
- D. S3 Transfer Acceleration on the bucket

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** A gateway endpoint has no additional charge, and it removes the NAT gateway's charge for this data. An interface endpoint would also be private, but it costs money for each hour and gigabyte. Another NAT gateway adds cost. Transfer Acceleration uses public edge locations.

</details>

## Question 3

**Domain:** Security
**Topic:** Interface endpoints

A container in a private subnet must read a secret from AWS Secrets Manager. The developer created an interface endpoint with private DNS. The IAM policy is correct, but each request times out.

What is the MOST likely cause?

- A. The secret uses a customer managed KMS key
- B. The endpoint has no entry in the subnet's route table
- C. The secret must be copied to another Region
- D. The endpoint's security group doesn't allow port 443 from the container

<details>
<summary>Answer</summary>

**Answer:** D

**Explanation:** A timeout points to the network, and the endpoint's security group must allow HTTPS from the caller. A missing key permission gives an access error, not a timeout. Interface endpoints use DNS and private addresses, while route table entries belong to gateway endpoints. The secret's Region isn't the problem.

</details>

## Question 4

**Domain:** Security
**Topic:** Network ACLs

An application in a public subnet receives unwanted traffic from one known IP address range. The security group must continue to allow HTTPS from everywhere else.

What should the developer do?

- A. Add a deny rule to the security group
- B. Add a deny rule to the subnet's network ACL, with a lower number than the allow rule
- C. Remove the subnet's route to the internet gateway
- D. Add an endpoint policy that denies the range

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** Network ACLs support deny rules, and the lowest number is evaluated first. Security groups only allow. Without the route, nobody could reach the application. Endpoint policies apply to traffic through VPC endpoints.

</details>

## Question 5

**Domain:** Security
**Topic:** Choosing a private path

A function in private subnets, without a NAT gateway, must write to Amazon DynamoDB and call a model with the Amazon Bedrock Converse API. Traffic must stay off the public internet.

Which TWO endpoints does the function need? (Select TWO.)

- A. A gateway endpoint for DynamoDB
- B. A gateway endpoint for Amazon Bedrock
- C. An interface endpoint for `bedrock`
- D. An interface endpoint for `bedrock-runtime`
- E. An interface endpoint for `execute-api`

<details>
<summary>Answer</summary>

**Answer:** A, D

**Explanation:** DynamoDB has a gateway endpoint, and model calls go to the runtime endpoint. Gateway endpoints exist only for S3 and DynamoDB. The endpoint without "runtime" is for managing models and settings. The last one is for private APIs in API Gateway.

</details>
