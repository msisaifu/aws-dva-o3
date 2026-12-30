# Day 12: VPC and private connectivity for developers

## Question 1

**Domain:** Security
**Topic:** Public and private subnets
**Day:** 12

A VPC has three subnets with these route tables:

```text
subnet-web     10.0.0.0/16 -> local    0.0.0.0/0 -> igw-0a1b
subnet-public  10.0.0.0/16 -> local    0.0.0.0/0 -> nat-0c2d
subnet-data    10.0.0.0/16 -> local
```

Which statement is correct?

- A. Only `subnet-public` is a public subnet, because of its name and its default route
- B. Both `subnet-web` and `subnet-public` are public subnets
- C. Only `subnet-web` is a public subnet
- D. All three are private until a resource gets a public IP address

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** A subnet is public when its route table has a route to an internet gateway, and only `subnet-web` has one. The name has no effect: `subnet-public` sends its traffic to a NAT gateway, which makes it a private subnet with a way out. A public IP address is also needed to reach a resource from the internet, but the route decides what kind of subnet it is.

</details>

## Question 2

**Domain:** Troubleshooting and Optimization
**Topic:** Joining a VPC
**Day:** 12

A developer attaches an existing Lambda function to two private subnets. The update fails with this message:

```text
The provided execution role does not have permissions
to call CreateNetworkInterface on EC2
```

What should the developer do?

- A. Attach `AWSLambdaVPCAccessExecutionRole` to the function's role
- B. Allow port 443 in the security group of the function
- C. Add a NAT gateway, so that the function can reach Amazon EC2
- D. Allow Amazon EC2 to invoke the function in its resource-based policy

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** Lambda creates network interfaces in the chosen subnets with the permissions of the execution role, and the managed policy contains exactly those actions. A security group controls traffic, not calls to the EC2 API. A NAT gateway gives a route to the internet and no permission. Amazon EC2 doesn't invoke the function here, so the resource-based policy isn't involved.

</details>

## Question 3

**Domain:** Security
**Topic:** Security group references
**Day:** 12

A Lambda function in a VPC connects to a PostgreSQL database on port 5432. The function's private IP addresses change over time. The database must accept connections from this function only.

Which inbound rule should the developer add to the database's security group?

- A. Port 5432 from the IP range of the whole VPC
- B. Port 5432 from `0.0.0.0/0`, because the subnet is private
- C. All ports from the function's current IP addresses
- D. Port 5432 from the function's security group

<details>
<summary>Answer</summary>

**Answer:** D

**Explanation:** A security group can name another security group as its source, so the rule keeps working when addresses change. The range of the VPC would let every resource in it connect. The range `0.0.0.0/0` is wider still, and a private subnet doesn't limit callers inside the VPC. The current addresses stop being correct when Lambda creates new network interfaces, and all ports are more than the function needs.

</details>

## Question 4

**Domain:** Development with AWS Services
**Topic:** Updating items
**Day:** 5

A profile page lets users change their phone number. After a change, the user's name and address have disappeared from the item in DynamoDB. The code contains:

```python
table.put_item(Item={"userId": user_id, "phone": phone})
```

What should the developer change?

- A. Add `ConsistentRead=True` to the call
- B. Use `update_item` to set only the `phone` attribute
- C. Add the condition `attribute_exists(userId)` to the call
- D. Use `batch_write_item` to write the item again

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** `PutItem` replaces the whole item, while `UpdateItem` changes only the attributes that you name. Consistent reads concern reading and aren't an option of a write. A condition checks that the item exists, but the call would still replace it completely. `BatchWriteItem` also puts whole items, so the other attributes would be lost again.

</details>

## Question 5

**Domain:** Development with AWS Services
**Topic:** When to use a VPC
**Day:** 12

A Lambda function reads a DynamoDB table and calls a weather API on the internet. A colleague suggests attaching it to a VPC "to make it more secure". No rule asks for private traffic, and the function uses no private resources.

What is the BEST advice?

- A. Attach it to public subnets, so that it keeps its internet access
- B. Attach it to private subnets, and add a gateway endpoint for DynamoDB
- C. Leave it outside the VPC, and limit its role to the actions that it needs
- D. Attach it to private subnets with a NAT gateway, and allow only port 443

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** A function needs a VPC only to reach private resources; otherwise IAM and TLS are enough. In a public subnet, the function gets no public IP address, so the weather API would become unreachable. A gateway endpoint covers DynamoDB but not the weather API. A NAT gateway would work, but it adds cost and parts to look after without meeting any requirement.

</details>

## Question 6

**Domain:** Development with AWS Services
**Topic:** API caching
**Day:** 4

A REST API returns product prices, and caching is turned on for the stage with the default settings. Customers sometimes see a price for up to five minutes after it has changed. A delay of 60 seconds is acceptable, and the backend should be called as rarely as possible.

What should the developer do?

- A. Set the cache's time to live to 60 seconds
- B. Turn off caching for the stage
- C. Increase the capacity of the cache
- D. Deploy the API again after each change of a price

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** The default time to live is 300 seconds, which explains the five minutes, and 60 seconds is the longest value that meets the requirement. Without a cache, each request would reach the backend. A bigger cache holds more responses but keeps them for the same time. A new deployment publishes changes to the API and isn't a way to refresh prices.

</details>

## Question 7

**Domain:** Security
**Topic:** Direction of traffic
**Day:** 12

A container runs in a private subnet whose route table has a default route to a NAT gateway. It can call a partner's API. Now the partner must be able to call the container over HTTPS, and the container must stay in the private subnet.

What should the developer do?

- A. Allow port 443 from the partner's addresses in the NAT gateway's settings
- B. Put an internet-facing load balancer in public subnets in front of the container
- C. Give the partner the public IP address of the NAT gateway
- D. Add an interface endpoint for the partner's API to the private subnet

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** A load balancer in public subnets accepts requests from the internet and passes them to the container on its private address. A NAT gateway lets private resources open connections outwards and never accepts new ones from outside, so neither a rule nor its address helps. An interface endpoint is for calls from the VPC to a service, which is the wrong direction.

</details>

## Question 8

**Domain:** Testing and Deployment
**Topic:** Checking the result of an invocation
**Day:** 3

After each deployment, a script invokes a Lambda function synchronously as a quick test. The function raised an exception, but the script reported success. The script checks only that `StatusCode` is 200. This was the response:

```json
{
  "StatusCode": 200,
  "FunctionError": "Unhandled",
  "ExecutedVersion": "$LATEST"
}
```

What should the developer change in the script?

- A. Invoke the function with the invocation type `Event`
- B. Expect the value 202 in `StatusCode`
- C. Set a longer read timeout for the call
- D. Fail the test when `FunctionError` is present

<details>
<summary>Answer</summary>

**Answer:** D

**Explanation:** For a synchronous call, `StatusCode` 200 says that Lambda accepted the request and ran the function. An exception in the code is reported in `FunctionError`, so the script must check that field too. With `Event`, Lambda answers with 202 before the function has finished, so the script would learn even less. A read timeout matters when no response arrives, and here one did.

</details>

## Question 9

**Domain:** Troubleshooting and Optimization
**Topic:** Timeouts and access errors
**Day:** 12

A function in a private subnet reads an S3 object through a gateway endpoint that has the default endpoint policy. The call returns this error after 40 milliseconds:

```text
An error occurred (AccessDenied) when calling the GetObject operation
```

Where should the developer look FIRST?

- A. At the route table of the function's subnet
- B. At the outbound rules of the function's security group
- C. At the permissions of the function's execution role
- D. At the function's timeout and memory settings

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** S3 answered quickly, so the network path works, and an `AccessDenied` error points to a missing or denied permission. A wrong route or a closed security group would make the call hang until it times out. The default endpoint policy allows everything, but an endpoint never replaces the role's IAM policy. A short timeout or little memory would produce a different error.

</details>

## Question 10

**Domain:** Troubleshooting and Optimization
**Topic:** Gateway endpoint routes
**Day:** 12

A developer creates a gateway endpoint for DynamoDB and associates it with the VPC's main route table. A function in a private subnet still can't reach DynamoDB, and its calls time out. The subnet uses its own route table, which has only the local route.

What should the developer do?

- A. Associate the endpoint with the route table of the function's subnet
- B. Allow port 443 in the security group of the gateway endpoint
- C. Turn on private DNS for the gateway endpoint
- D. Move the function to a subnet in another Availability Zone

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** A gateway endpoint works through an entry in a route table, so it helps only subnets whose own table contains that entry. A gateway endpoint has no security group. Private DNS is a setting of interface endpoints. The Availability Zone doesn't matter, because the missing route is the problem.

</details>

## Question 11

**Domain:** Development with AWS Services
**Topic:** Delayed delivery
**Day:** 6

Customers can cancel an order in the first 10 minutes. Orders are sent to an SQS standard queue, and consumers must not receive any order before those 10 minutes are over. The code of the producers and consumers can't be changed.

What should the developer do?

- A. Set the receive message wait time of the queue to 10 minutes
- B. Set the message retention period of the queue to 10 minutes
- C. Attach a dead-letter queue with a `maxReceiveCount` of 10
- D. Set the delivery delay of the queue to 10 minutes

<details>
<summary>Answer</summary>

**Answer:** D

**Explanation:** The delivery delay of a queue hides each new message for up to 15 minutes before its first delivery, and no code changes. The receive wait time is for long polling: it lasts 20 seconds at most, and a message that arrives is returned at once. A retention of 10 minutes would delete orders that aren't processed in time. A `maxReceiveCount` counts failed attempts and doesn't postpone anything.

</details>

## Question 12

**Domain:** Security
**Topic:** S3 from an on-premises network
**Day:** 12

A company's data centre is connected to a VPC through AWS Direct Connect. Servers in the data centre must read objects from Amazon S3 through the VPC and its private addresses. The VPC already has a gateway endpoint for S3, but the servers can't use it.

What should the developer do?

- A. Add the data centre's address range to the gateway endpoint's policy
- B. Create an interface endpoint for S3 in the VPC
- C. Create a second gateway endpoint for S3 for the data centre
- D. Add a NAT gateway, and route the data centre's requests to it

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** An interface endpoint has private IP addresses in the VPC, which the servers can reach over Direct Connect. A gateway endpoint is only a route table entry for subnets of the VPC, so neither a policy nor a second one makes it reachable from outside. A NAT gateway leads to S3's public addresses and doesn't meet the requirement for private ones.

</details>

## Question 13

**Domain:** Security
**Topic:** Private files with CloudFront
**Day:** 9

A media company delivers single large files to customers around the world through CloudFront. Each link must work only for the customer's own IP address range, only after a start time, and only for a few hours.

Which solution should the developer use?

- A. An S3 presigned URL with a short expiry
- B. An AWS WAF rule with an IP set for each customer
- C. A CloudFront signed URL with a custom policy
- D. A Cognito identity pool with a role for guests

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** A CloudFront signed URL can limit the expiry, the start time and the IP range for a file. An S3 presigned URL has only an expiry and goes around CloudFront. A WAF rule applies to the distribution, so it can't tie one link to one customer and a period. An identity pool gives AWS credentials to an app and doesn't create limited links.

</details>

## Question 14

**Domain:** Troubleshooting and Optimization
**Topic:** NAT gateway placement
**Day:** 12

A function in `subnet-app` calls a public API, and each call times out. The security groups and network ACLs allow the traffic. The NAT gateway was created in `subnet-app2`.

```text
subnet-app    10.0.0.0/16 -> local    0.0.0.0/0 -> nat-0c2d
subnet-app2   10.0.0.0/16 -> local
subnet-web    10.0.0.0/16 -> local    0.0.0.0/0 -> igw-0a1b
```

What is the cause?

- A. The NAT gateway is in a subnet without a route to the internet gateway
- B. The function's subnet has no direct route to the internet gateway
- C. The function must be in the same subnet as the NAT gateway
- D. The NAT gateway needs a resource policy that allows the function

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** The function's traffic reaches the NAT gateway, but from `subnet-app2` it can't go any further. The NAT gateway belongs in a public subnet such as `subnet-web`. A direct route from the function's subnet to the internet gateway wouldn't help, because a function gets no public IP address. The NAT gateway is meant to serve other subnets, and it has no resource policy.

</details>

## Question 15

**Domain:** Troubleshooting and Optimization
**Topic:** Storage of deleted objects
**Day:** 6

A bucket has versioning turned on. An application deletes thousands of temporary objects every day, and they no longer appear in listings. The bucket's storage cost still grows each month. Deleted objects must stay recoverable for 7 days.

What should the developer do?

- A. Suspend versioning, which removes the old versions
- B. Delete the delete markers with a scheduled function
- C. Move the current versions to S3 Standard-IA after 7 days
- D. Add a lifecycle rule that expires noncurrent versions after 7 days

<details>
<summary>Answer</summary>

**Answer:** D

**Explanation:** In a versioned bucket, a simple delete only adds a delete marker, and the data stays as a noncurrent version until a lifecycle rule removes it. Suspending versioning doesn't delete the versions that exist. Removing a delete marker brings the object back. Moving current versions doesn't affect the deleted objects, which take up the space.

</details>

## Question 16

**Domain:** Troubleshooting and Optimization
**Topic:** Private DNS
**Day:** 12

A developer creates an interface endpoint for Secrets Manager with private DNS turned off. A function in the VPC has no route to the internet. Its call with the normal SDK settings times out, although the endpoint's security group allows port 443 from the function.

What should the developer do, without changing the code?

- A. Add a route from the function's subnet to the endpoint
- B. Turn on private DNS for the endpoint, with DNS hostnames and DNS resolution on in the VPC
- C. Replace the endpoint with a gateway endpoint for Secrets Manager
- D. Add `secretsmanager:GetSecretValue` to the endpoint's security group

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** Without private DNS, the normal service name leads to the public addresses, which the function can't reach. With private DNS, the same name leads to the endpoint. An interface endpoint has addresses inside the VPC, so the local route is enough. Gateway endpoints exist only for S3 and DynamoDB. A security group contains ports and sources, not IAM actions.

</details>

## Question 17

**Domain:** Development with AWS Services
**Topic:** Application configuration
**Day:** 2

A team wants to change a feature setting while its application is running, without a new deployment of the code. Each change should be validated first, reach the application gradually, and be rolled back automatically if an alarm is raised.

Which service fits BEST?

- A. AWS Secrets Manager with automatic rotation
- B. Lambda environment variables with a new function version
- C. AWS AppConfig with a deployment strategy
- D. Parameter Store with a standard parameter

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** AWS AppConfig validates a configuration, rolls it out over time and can roll it back when a CloudWatch alarm is raised. Secrets Manager stores and rotates secrets, and has no gradual rollout of settings. A change to environment variables needs an update of the function. A standard parameter stores the value, but the validation, rollout and rollback would be custom code.

</details>

## Question 18

**Domain:** Troubleshooting and Optimization
**Topic:** NAT gateway cost
**Day:** 12

Functions in private subnets send 5,000 GB a month through a NAT gateway: 4,200 GB to an S3 bucket in the same Region, and 800 GB to a partner's API on the internet. Assume that the NAT gateway costs AUD 0.06 for each GB processed.

How much of this data processing charge does a gateway endpoint for S3 save each month?

- A. AUD 48
- B. AUD 126
- C. AUD 300
- D. AUD 252

<details>
<summary>Answer</summary>

**Answer:** D

**Explanation:** Only the S3 traffic moves to the gateway endpoint, which has no additional charge, so 4,200 x 0.06 = AUD 252 is saved. AUD 48 is the charge that remains for the partner's API. AUD 300 is the whole charge of today, but the partner's traffic still needs the NAT gateway. AUD 126 assumes that a gateway endpoint costs half as much per GB.

</details>

## Question 19

**Domain:** Security
**Topic:** Network ACL rules
**Day:** 12

A web server in a public subnet should answer HTTPS requests from the internet. Its security group allows port 443. The subnet's new custom network ACL has no rules yet, except the final rule that denies everything.

Which rules does the network ACL need? (Select TWO.)

- A. Inbound: allow TCP port 443 from `0.0.0.0/0`
- B. Inbound: allow TCP ports 1024 to 65535 from `0.0.0.0/0`
- C. Outbound: allow TCP port 443 to `0.0.0.0/0`
- D. Outbound: allow TCP ports 1024 to 65535 to `0.0.0.0/0`
- E. Outbound: allow all traffic to the server's security group

<details>
<summary>Answer</summary>

**Answer:** A, D

**Explanation:** Requests arrive on port 443, and the replies go back to the temporary port that the client chose, usually between 1024 and 65535. A network ACL is stateless, so the replies need a rule of their own. The other two port rules would be for connections that the server opens itself. A network ACL works with address ranges and can't name a security group.

</details>

## Question 20

**Domain:** Troubleshooting and Optimization
**Topic:** Availability Zones
**Day:** 12

A Lambda function is attached to one private subnet, because it reads from a database cluster that has instances in three Availability Zones. When one Availability Zone had problems, the function failed, although the database stayed available.

What should the developer do?

- A. Attach the function to private subnets in at least two Availability Zones
- B. Add a second security group to the function
- C. Attach the function to a public subnet in the same Availability Zone
- D. Increase the function's reserved concurrency

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** A subnet lies in a single Availability Zone, so a function with one subnet depends on that zone. With subnets in other zones, Lambda can go on running the function there. A security group controls traffic and has no effect on zones. A public subnet in the same zone would have failed too. Reserved concurrency sets how many executions may run, not where.

</details>

## Question 21

**Domain:** Security
**Topic:** Access for an organisation
**Day:** 8

A bucket must be readable by roles in all accounts of a company's AWS organisation. Accounts are added every month, and the bucket policy shouldn't change each time. The roles have the necessary IAM permissions.

Which addition to the bucket policy's allow statement meets the requirement?

- A. A `Principal` element with a list of the current account IDs
- B. A `Principal` of `*` with a condition on `aws:PrincipalOrgID`
- C. A `Principal` of `*` with a condition on `aws:SecureTransport`
- D. A `Principal` element with an IAM group from each account

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** The condition on `aws:PrincipalOrgID` accepts only callers from the organisation, including accounts that join later. A list of account IDs has to be edited for each new account. A condition on `aws:SecureTransport` only asks for HTTPS and would open the bucket to every AWS customer. A group can't be a principal in a policy.

</details>

## Question 22

**Domain:** Security
**Topic:** Endpoint policies
**Day:** 12

A function's role allows `s3:GetObject` on the buckets `app-data` and `app-archive`. The function is in a private subnet and reaches S3 only through a gateway endpoint with this policy:

```json
{
  "Version": "2012-10-17",
  "Statement": [{
    "Effect": "Allow",
    "Principal": "*",
    "Action": "s3:*",
    "Resource": ["arn:aws:s3:::app-data", "arn:aws:s3:::app-data/*"]
  }]
}
```

What can the function do through the endpoint?

- A. Read from both buckets, because the role allows it
- B. Read from neither bucket, because the policy names no role
- C. Read objects in `app-data` only
- D. Read, write and delete objects in `app-data`

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** A request must be allowed by the role and by the endpoint policy, and only reading from `app-data` is allowed by both. The role's permission for `app-archive` doesn't help, because the endpoint policy doesn't let that request through. The principal `*` includes the function's role. An endpoint policy gives no permissions, so `s3:*` doesn't add writing or deleting to the role.

</details>

## Question 23

**Domain:** Troubleshooting and Optimization
**Topic:** Rotation in a private subnet
**Day:** 12

A Lambda function rotates a database password for Secrets Manager. It runs in private subnets without internet access, and its security group may connect to the database. Each rotation times out. The log shows that the function stops at its first call, which is `DescribeSecret`.

What should the developer do?

- A. Allow `secretsmanager:DescribeSecret` in the function's role
- B. Allow the database's port in the function's security group
- C. Increase the number of days between two rotations
- D. Add an interface endpoint for Secrets Manager to the VPC

<details>
<summary>Answer</summary>

**Answer:** D

**Explanation:** The function needs a network path to the database and also to Secrets Manager, and an interface endpoint gives it a private one. A missing permission would return an access error quickly and wouldn't time out. The connection to the database isn't the problem, because the function never gets that far. Rotating less often changes nothing about the failing call.

</details>

## Question 24

**Domain:** Security
**Topic:** On-demand rotation
**Day:** 10

A company's rules ask for new key material after each security incident. An application uses a symmetric customer managed KMS key, which already rotates automatically once a year. After an incident today, the material must be replaced today. The application's configuration, which contains the key's ARN, can't be changed.

What should the developer do?

- A. Rotate the key on demand
- B. Create a new key, and schedule the old one for deletion
- C. Turn automatic rotation off and on again
- D. Create a new alias for the existing key

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** On-demand rotation creates new key material at once and keeps the key's ID and ARN. A new key has a different ARN, and deleting the old one would make existing data unreadable. Turning automatic rotation off and on doesn't start a rotation; it only affects the schedule. An alias is another name for the key and doesn't change its material.

</details>

## Question 25

**Domain:** Security
**Topic:** aws:SourceVpce
**Day:** 12

A bucket policy contains this statement. The endpoint `vpce-1a2b3c` belongs to an application's VPC.

```json
{
  "Effect": "Deny",
  "Principal": "*",
  "Action": "s3:GetObject",
  "Resource": "arn:aws:s3:::amzn-s3-demo-bucket/*",
  "Condition": { "StringNotEquals": { "aws:SourceVpce": "vpce-1a2b3c" } }
}
```

An administrator, whose role allows all S3 actions, tries to download an object with the CLI from a laptop at home. What happens?

- A. The download works, because the role allows all S3 actions
- B. The download fails, because the request doesn't come through the endpoint
- C. The download works, because the condition applies only inside the VPC
- D. The download fails, because the administrator isn't named as a principal

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** A request from the internet doesn't come through the named endpoint, so the condition is true and the explicit deny applies. An explicit deny wins over every allow, even that of an administrator. The condition is checked for all requests, wherever they come from. The principal `*` includes the administrator, and a deny statement isn't a list of people who have access.

</details>

## Question 26

**Domain:** Troubleshooting and Optimization
**Topic:** Endpoints for Amazon Bedrock
**Day:** 12

A function in private subnets without internet access calls a model with the Amazon Bedrock Converse API. The VPC has this endpoint, with private DNS turned on and a security group that allows port 443 from the function:

```text
com.amazonaws.ap-southeast-2.bedrock    Interface    available
```

The calls time out. What should the developer do?

- A. Add a gateway endpoint for Amazon Bedrock to the route table
- B. Add a rule for port 443 to the endpoint's policy
- C. Add an interface endpoint for `bedrock-runtime`
- D. Add `bedrock:InvokeModel` to the function's role

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** Model calls go to the `bedrock-runtime` endpoint, and the existing endpoint is only for managing models and settings. Gateway endpoints exist only for S3 and DynamoDB. An endpoint policy contains principals, actions and resources, not ports. The missing permission `bedrock:InvokeModel` would give an access error and not a timeout.

</details>

## Question 27

**Domain:** Development with AWS Services
**Topic:** AWS PrivateLink for your own service
**Day:** 12

A team runs an internal API in its VPC. Applications in 12 other VPCs of the company must call it privately. Several of these VPCs use the same IP address range as the team's VPC.

Which steps should be part of the solution? (Select TWO.)

- A. Peer the team's VPC with each of the 12 VPCs
- B. Put a Network Load Balancer in front of the API, and offer it as an endpoint service
- C. Create a gateway endpoint for the API in each of the 12 VPCs
- D. Create an interface endpoint for the service in each of the 12 VPCs
- E. Add a NAT gateway to the team's VPC, and share its address

<details>
<summary>Answer</summary>

**Answer:** B, D

**Explanation:** With AWS PrivateLink, the team offers its service behind a Network Load Balancer, and each consumer reaches it through an interface endpoint with an address of its own VPC. Overlapping address ranges don't matter, because the networks aren't joined. VPC peering doesn't work with overlapping ranges. Gateway endpoints are only for S3 and DynamoDB. A NAT gateway is for outgoing connections and can't receive the calls.

</details>

## Question 28

**Domain:** Security
**Topic:** Secrets in several Regions
**Day:** 11

An application runs in two Regions. In both, it reads the same API key from Secrets Manager. The key rotates every 30 days, and both Regions must then get the new value. The team wants no custom code for copying.

What should the developer do?

- A. Create two separate secrets, and turn on rotation for each
- B. Store the key in an advanced parameter in one Region
- C. Add an interface endpoint for Secrets Manager in both Regions
- D. Replicate the secret to the second Region

<details>
<summary>Answer</summary>

**Answer:** D

**Explanation:** Secrets Manager can replicate a secret to other Regions and keeps the copies up to date after a rotation. Two separate secrets would rotate independently and get different values. Parameter Store has no built-in copies in other Regions and doesn't rotate values. An interface endpoint is a private network path and doesn't copy anything.

</details>

## Question 29

**Domain:** Security
**Topic:** Endpoints and KMS
**Day:** 12

A function in private subnets without internet access calls only `GetSecretValue`. The secret is encrypted with a customer managed KMS key. The function's role allows reading the secret and `kms:Decrypt` on the key. The team wants to pay for as few endpoints as possible.

Which endpoints does the VPC need?

- A. An interface endpoint for Secrets Manager only
- B. An interface endpoint for Secrets Manager and another for KMS
- C. An interface endpoint for KMS only
- D. A gateway endpoint for Secrets Manager and an interface endpoint for KMS

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** The function sends a single request, to Secrets Manager, and that service calls KMS itself with the role's permission. The function therefore needs the permission `kms:Decrypt`, but no network path of its own to KMS. An endpoint for KMS would be needed only if the code called KMS directly. Secrets Manager has no gateway endpoint, because only S3 and DynamoDB do.

</details>

## Question 30

**Domain:** Security
**Topic:** Planning network paths
**Day:** 12

A Lambda function must query a private Amazon RDS database, write to DynamoDB, read a secret from Secrets Manager, and call a payment API on the internet. Traffic to AWS services must not use the public internet, at the lowest cost that meets this rule. The function is attached to private subnets, and its security groups are correct.

What else does the function need? (Select THREE.)

- A. A gateway endpoint for DynamoDB
- B. An interface endpoint for DynamoDB
- C. An interface endpoint for Secrets Manager
- D. A NAT gateway in a public subnet, with a route from the private subnets
- E. An interface endpoint for the payment API
- F. A route from the private subnets to an internet gateway

<details>
<summary>Answer</summary>

**Answer:** A, C, D

**Explanation:** DynamoDB is reached through a gateway endpoint without additional charge, Secrets Manager through an interface endpoint, and the payment API through the NAT gateway. The database needs only the local route. An interface endpoint for DynamoDB would also be private, but it costs money for each hour and gigabyte. The payment API is an ordinary service on the internet, so there is no endpoint for it. A route to an internet gateway doesn't help a function, because it gets no public IP address.

</details>
