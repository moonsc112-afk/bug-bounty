# Java/Maven build in the Docker sandbox

Use for a Java or Spring repo build that is heavy or long on the Windows host. The fresh `shell` kit is Debian 13 with git, curl, docker and python3, and no Java, Maven or Postgres. Size the shape from the compiler: 8 vCPU / 16 GB is comfortable for a 600-file Maven module; 4 vCPU / 8 GB is enough for a small module but tight with a database and a full test suite.

## Inventory first

```bash
for x in java javac mvn git curl docker psql pg_ctl initdb; do printf "%-8s " "$x"; command -v "$x" || echo MISSING; done
free -h; df -h / /home/agent
```

## JDK from the GitHub release, not Adoptium API

`api.adoptium.net` is commonly blocked by the sandbox network policy. Use the Temurin tarball from its GitHub release. Resolve the asset URL on the host with `gh api repos/adoptium/temurin25-binaries/releases/latest --jq` and keep the Linux x64 JDK asset, then download that URL inside the sandbox with `curl -L -o`. Install:

```bash
cd /home/agent/workspace
curl -L --retry 2 -o jdk25.tar.gz "<asset-url-from-gh-api>"
mkdir -p /home/agent/jdk25
tar -xzf jdk25.tar.gz -C /home/agent/jdk25 --strip-components=1
/home/agent/jdk25/bin/java -version
rm -f jdk25.tar.gz
```

Do not rely on `apt-get install openjdk-25-jdk` on Debian 13; the package is usually absent from the cached indices.

## Maven from Maven Central

A repo's `mvnw` can be present without `.mvn/wrapper/maven-wrapper.properties` (the published snapshot omitted the wrapper directory), and then it fails with `cannot open ./.mvn/wrapper/maven-wrapper.properties`. Install Maven directly:

```bash
cd /home/agent/workspace
curl -sL --retry 2 -o maven.tar.gz https://repo.maven.apache.org/maven2/org/apache/maven/apache-maven/3.9.11/apache-maven-3.9.11-bin.tar.gz
mkdir -p /home/agent/maven
tar -xzf maven.tar.gz -C /home/agent/maven --strip-components=1
JAVA_HOME=/home/agent/jdk25 /home/agent/maven/bin/mvn -v
```

Export both in every exec shell:

```bash
export JAVA_HOME=/home/agent/jdk25
export PATH=$JAVA_HOME/bin:/home/agent/maven/bin:$PATH
```

If Maven Central is blocked, add the host to the sandbox policy first: `sbx --cloud policy allow network "repo.maven.apache.org:443" --sandbox <id>`.

## Classify build failures before retrying

- `license-maven-plugin:check` fails on an unmodified clone: add `-Dlicense.skip=true`. It is a header check, not a code failure.
- `openapi-generator-maven-plugin` fails on a missing `src/main/resources/*.openapi.json` or `src/test/resources/*.openapi.json`: generated specs were omitted from the snapshot. Fetching the spec from an older release may let generation pass, but it is a hybrid of two versions; record it and do not present the build as the reviewed commit.
- `Could not find artifact ...:jar` for an unpublished sibling (for example a Kotlin/JVM library): the snapshot is incomplete. An empty stub jar lets Maven resolve it, but the next failure is the real code; do not call the app buildable.
- `package CryptoServerAPI does not exist` / `CryptoServerCXI does not exist`: proprietary HSM SDK (Utimaco). There is no public artifact. Stop; the snapshot cannot compile. Do not stub crypto classes to force a green build.
- `system`-scope jars in `pom.xml` (`<systemPath>lib/...jar</systemPath>`): verify the file exists in the tree before starting. A locally present jar plus a missing sibling is common.

When a published snapshot fails on these, report the exact missing artifacts as a fact about the program's transparency, then switch to a live endpoint or a library/SQL-level proof. Do not spend more time trying to reconstruct proprietary dependencies.

## Postgres for DB-backed logic tests

Start the official image in a container, then check readiness:

```bash
docker run -d --name pg-race -e POSTGRES_PASSWORD=race -p 5432:5432 postgres:15-alpine
docker exec pg-race pg_isready -U postgres
```

For SQL, write the file locally, copy it into the sandbox and pipe it:

```bash
sbx --cloud cp race.sql <id>:/home/agent/race.sql
sbx --cloud exec <id> bash -lc 'docker exec -i pg-race psql -U postgres -t -A < /home/agent/race.sql'
```

Do not inline SQL with nested quotes in `sbx --cloud exec ... bash -lc '...'`. The nested shell strips `$q$`, `$`, and single quotes, and PostgreSQL then sees identifiers or empty parameters. Files avoid the quoting layer entirely.

## Detached build with a done marker

```bash
cd /home/agent/workspace/<repo>
export JAVA_HOME=/home/agent/jdk25 PATH=$JAVA_HOME/bin:/home/agent/maven/bin:$PATH
setsid nohup bash -c "mvn -B -DskipTests -Dlicense.skip=true package > /home/agent/build.log 2>&1; echo RC=\$? > /home/agent/build.done" > /dev/null 2>&1 < /dev/null &
```

Poll `tail build.log` and `cat build.done`; do not re-issue the launch when the exec stream closes or the foreground call times out. Read the first `[ERROR]` block and its `Caused by`, not only the final `BUILD FAILURE` line.
