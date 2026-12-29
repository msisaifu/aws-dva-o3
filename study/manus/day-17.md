# Day 17: CodeCommit alternatives, CodeBuild and artifact management

**Domain:** Testing and Deployment (22%)

Yesterday you deployed from your own computer. Today a clean machine does the work: it fetches the code, installs the dependencies, runs the tests, and leaves a package that everybody can trust.

## Objectives

- [ ] Name the stages from a commit to a deployment
- [ ] Choose where to keep source code, and connect it to AWS
- [ ] Write a `buildspec.yml` with tests, a report, a cache and an artifact
- [ ] Give a build its secrets without writing them down
- [ ] Explain what AWS CodeArtifact is for
- [ ] Find out why a build failed

## Core concepts

### From commit to deployment

```flow
**Source:** a commit in GitHub, GitLab, Bitbucket or CodeCommit starts the pipeline
**Build:** CodeBuild installs, tests and packages
**Artifact:** the package goes to S3, or an image goes to ECR
**Deploy:** CodeDeploy, CloudFormation or Amazon ECS releases that same package
```

**Build once, deploy many times.** Test and production get the same artifact. Only the configuration differs, and it comes from Parameter Store, AWS AppConfig or stack parameters.

### Where the source lives

| | Connect through |
| --- | --- |
| GitHub, GitLab, Bitbucket | An **AWS CodeConnections** connection. You approve it once in the console, and no token is stored in your pipeline. |
| AWS CodeCommit | IAM. No external account is needed. |
| Amazon S3 | A bucket with **versioning** turned on |

**About CodeCommit:** in July 2024, AWS closed it to new customers. In **November 2025, it opened again**, with full support. Many courses still say that it's gone. It isn't on the DVA-C03 list of services, but repositories, branches and tags are.

### AWS CodeBuild

**CodeBuild** starts a fresh container for each build and charges for the time that it runs. There is no server to look after. A file called **`buildspec.yml`**, in the root of the source, says what to do:

| Part | Contains |
| --- | --- |
| `env` | `variables`, `parameter-store`, `secrets-manager`, `exported-variables` |
| `phases` | `install`, `pre_build`, `build`, `post_build` |
| `reports` | Test results and coverage to show in the console |
| `artifacts` | Files to keep after the build |
| `cache` | Folders to reuse next time |

- A command that returns an error stops its phase.
- If **`build`** fails, **`post_build` still runs**. So `post_build` must check `CODEBUILD_BUILD_SUCCEEDING` before it publishes anything. If `install` or `pre_build` fails, the build ends.
- CodeBuild also **tries to upload the artifacts** after a failed `build`. Create the package only after the tests, so that there is nothing to upload.
- `finally` commands run at the end of a phase, whether it worked or not.
- CodeBuild sets useful variables, such as `CODEBUILD_RESOLVED_SOURCE_VERSION` (the commit ID) and `CODEBUILD_BUILD_NUMBER`.

### Variables and secrets

| Kind | Where | Visible to |
| --- | --- | --- |
| Plain settings | `env: variables` | Everybody who can read the source or the project |
| Settings and simple secrets | `env: parameter-store` | Fetched at the start of the build |
| Passwords and keys | `env: secrets-manager` | Fetched at the start of the build |

- The **CodeBuild service role** needs permission to read them. It also needs CloudWatch Logs, the artifact bucket, and whatever else the build uses.
- CodeBuild hides these values in the log with `***`. A script can still print them in another form, so never echo them.
- A person or a pull request that can change the buildspec can use the role. Give a build of untrusted code a role with almost no permissions.

### Cache and reports

- **S3 cache:** shared between all build machines. Good for dependency folders that download slowly.
- **Local cache:** on the build machine. It is faster, but may be empty next time. Its modes are source, custom, and **Docker layer** cache.
- **Test reports** accept formats such as JUnit XML and Cucumber JSON, and show trends. They expire after **30 days**. Export them to S3 to keep them.

To build a container image inside CodeBuild, the project needs **privileged mode**.

### AWS CodeArtifact

**CodeArtifact** is a private store for packages: npm, PyPI, Maven, NuGet and others.

| Term | Meaning |
| --- | --- |
| Domain | The organisation's shared storage and encryption key |
| Repository | A collection of packages with its own address |
| **Upstream** | Another repository that is searched next |
| External connection | A link to a public registry, such as npmjs or PyPI |

```flow
`npm install` asks your **repository**
Is the package there?
Yes: return it | No: ask the **upstream** repository
The upstream fetches it from **npmjs**, and keeps a copy
```

- `aws codeartifact login --tool npm` configures the package manager. The token lasts **12 hours** by default.
- Benefits: private packages, copies that remain when a public package disappears, and control over what teams may use.

| Store | For |
| --- | --- |
| **CodeArtifact** | Packages that other code depends on |
| **Amazon ECR** | Container images |
| **Amazon S3** | Build output, such as a .zip file |

## Exam traps and keywords

| If you see | Think |
| --- | --- |
| "Run tests and package on each commit" | CodeBuild |
| "File that defines build commands" | `buildspec.yml` |
| "Speed up builds that download many packages" | Cache |
| "Password needed during the build" | `secrets-manager` in the buildspec |
| "Share private npm packages between teams" | CodeArtifact |
| "Docker command fails in CodeBuild" | Privileged mode |
| "`AccessDenied` during a build" | The CodeBuild service role |

- **Trap: `post_build` runs only after a successful build.** It also runs when `build` failed.
- **Trap: build again for production.** Promote the artifact that you tested.
- **Trap: CodeArtifact for images.** That is ECR.
- **Trap: `appspec.yml` in CodeBuild.** That file belongs to CodeDeploy.

## Hands-on lab

A few short builds on a small machine cost a few US cents at most, and part of them may be covered by the free tier.

- [ ] Take the project from Days 15 and 16: `template.yaml`, `src/app.py` and `test_app.py`. Add an empty `src/requirements.txt`.
- [ ] Save this as `buildspec.yml`:

```yaml
version: 0.2

env:
  variables:
    AWS_DEFAULT_REGION: ap-southeast-2

phases:
  install:
    runtime-versions:
      python: 3.13
    commands:
      - pip install aws-sam-cli boto3 "moto[dynamodb]" pytest pytest-cov
  pre_build:
    commands:
      - sam validate --lint
  build:
    commands:
      - PYTHONPATH=src pytest --junitxml=reports/tests.xml --cov=app
      - sam build
      - sam package --resolve-s3 --output-template-file packaged.yaml
  post_build:
    commands:
      - '[ "$CODEBUILD_BUILD_SUCCEEDING" = "1" ] || exit 1'
      - echo "Packaged commit $CODEBUILD_RESOLVED_SOURCE_VERSION"

reports:
  tests:
    files: [tests.xml]
    base-directory: reports
    file-format: JUNITXML

artifacts:
  files: [packaged.yaml]

cache:
  paths:
    - /root/.cache/pip/**/*
```

- [ ] Run the same commands on your computer first. A build that fails locally will fail in CodeBuild too, only slower.
- [ ] Create a bucket for the source, turn on versioning, and upload the project as `source.zip`. Create a second bucket for the artifact.
- [ ] Create a CodeBuild project in the console with the S3 source, a current Amazon Linux image, the artifact bucket and an S3 cache. Let it create a service role.
- [ ] Start a build. If it stops with `AccessDenied`, read which action is missing, and add **only that** to the role. `sam package` needs access to the SAM bucket.
- [ ] Find the test report, the artifact and the duration of each phase.
- [ ] Break a test on purpose, upload the source again, and start a build. Check that no artifact was published.
- [ ] Start a good build twice, and compare the duration of `install` with and without the cache.
- [ ] Clean up: delete the project, its reports, role and log group, and both buckets. Keep the source for Day 18.

## Flashcards

- Which file tells CodeBuild what to do? :: `buildspec.yml`
- What are the four phases of a buildspec? :: `install`, `pre_build`, `build` and `post_build`.
- Does `post_build` run after a failed `build`? :: Yes. Check `CODEBUILD_BUILD_SUCCEEDING` first.
- Which role gives a build its AWS permissions? :: The CodeBuild service role.
- How does a build get a password safely? :: From Secrets Manager, through `env: secrets-manager`.
- What does CodeBuild need to build container images? :: Privileged mode.
- How long do CodeBuild test reports last? :: 30 days, unless you export them to S3.
- What does CodeArtifact store? :: Software packages, such as npm and PyPI packages.
- What is an upstream repository? :: A repository that CodeArtifact searches when the first one lacks a package.
- How long does a CodeArtifact token last by default? :: 12 hours.
- Is CodeCommit open to new customers? :: Yes, again since November 2025.
- Why build once and deploy many times? :: So that production gets exactly the package that was tested.

## Sources

- [Buildspec reference](https://docs.aws.amazon.com/codebuild/latest/userguide/build-spec-ref.html)
- [Build phase transitions](https://docs.aws.amazon.com/codebuild/latest/userguide/view-build-details-phases.html)
- [Environment variables in builds](https://docs.aws.amazon.com/codebuild/latest/userguide/build-env-ref-env-vars.html)
- [Build caching](https://docs.aws.amazon.com/codebuild/latest/userguide/build-caching.html)
- [Test reports](https://docs.aws.amazon.com/codebuild/latest/userguide/test-reporting.html)
- [CodeArtifact concepts](https://docs.aws.amazon.com/codeartifact/latest/ug/codeartifact-concepts.html)
- [CodeArtifact tokens](https://docs.aws.amazon.com/codeartifact/latest/ug/tokens-authentication.html)
- [Upstream repositories](https://docs.aws.amazon.com/codeartifact/latest/ug/repos-upstream.html)
- [CodeCommit returns to general availability](https://aws.amazon.com/blogs/devops/aws-codecommit-returns-to-general-availability/)
- [Connections in CodePipeline](https://docs.aws.amazon.com/codepipeline/latest/userguide/connections.html)

## Question 1

**Domain:** Testing and Deployment
**Topic:** Buildspec phases

A build runs its tests in the `build` phase and uploads a package to Amazon S3 in `post_build`. After a test fails, a new package still appears in the bucket.

What should the developer do?

- A. Move the tests to the `artifacts` section
- B. Turn on the local cache
- C. In `post_build`, check that the build is succeeding before the upload
- D. Rename the file to `appspec.yml`

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** The last phase runs even when the build phase fails, so it must check the variable that CodeBuild provides. The artifacts section lists files and runs nothing. A cache affects speed only. The other file name belongs to CodeDeploy.

</details>

## Question 2

**Domain:** Security
**Topic:** Build secrets

A build needs a token for a private service. The token is now a plain environment variable in the project, and a reviewer has seen it in the console.

What is the MOST secure solution?

- A. Store the token in AWS Secrets Manager, refer to it in the buildspec, and let the service role read it
- B. Put the token in the buildspec, encoded with Base64
- C. Commit the token to a private branch
- D. Pass the token as a parameter each time that the build starts

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** The buildspec contains only the secret's name, and access is controlled and recorded. The old token should be replaced too. Base64 is an encoding that anyone can reverse. A private branch keeps the token in the history. Parameters given at the start appear in the build's details.

</details>

## Question 3

**Domain:** Testing and Deployment
**Topic:** CodeArtifact

Five teams share internal Python packages. They also want builds to continue when a public package is removed from PyPI.

Which solution needs the LEAST operational effort?

- A. A PyPI server on an Amazon EC2 instance
- B. All packages copied into each Git repository
- C. An Amazon ECR repository for each package
- D. A CodeArtifact repository with an upstream that connects to PyPI

<details>
<summary>Answer</summary>

**Answer:** D

**Explanation:** CodeArtifact stores private packages and keeps copies of the public ones that were used. A server of your own must be updated and backed up. Copies in every repository become outdated and large. ECR stores container images.

</details>

## Question 4

**Domain:** Troubleshooting and Optimization
**Topic:** Build speed

Each build downloads 400 MB of the same dependencies, which takes four minutes. Builds run on different build machines, a few hours apart.

Which change shortens the builds MOST reliably?

- A. A longer build timeout
- B. An Amazon S3 cache for the dependency folder
- C. A local source cache
- D. A second `install` phase

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** A cache in S3 is available to every build machine, also hours later. A longer timeout changes nothing about the speed. A local cache stays on one machine and is often gone after hours, and the source mode covers only Git data. A buildspec has one install phase.

</details>

## Question 5

**Domain:** Testing and Deployment
**Topic:** Container builds

A CodeBuild project should build a container image and push it to Amazon ECR. The build fails with "Cannot connect to the Docker daemon". After that is corrected, the push is refused.

Which TWO changes are needed? (Select TWO.)

- A. Turn on privileged mode for the project
- B. Store the image as a CodeArtifact package
- C. Turn on test reports
- D. Give the service role permission to push to the ECR repository
- E. Add an `appspec.yml` file

<details>
<summary>Answer</summary>

**Answer:** A, D

**Explanation:** The Docker daemon runs only in privileged mode, and the push uses the service role's permissions. CodeArtifact stores packages, not images. Reports show test results. The last file describes a CodeDeploy deployment.

</details>
