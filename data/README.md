# Data

## Capstone corpus: Kubernetes documentation

| | |
|---|---|
| Source | https://github.com/kubernetes/website, folder `content/en/docs/` |
| Commit | `3b070172275083039fe503a2e8be7a33449f589c` (2026-12-17) |
| Downloaded | 2026-12-17 |
| License | [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/), © The Kubernetes Authors |
| Documents | 489 Markdown files, 5.8 MB, in `data/corpus/k8s/` |
| Format | Markdown with YAML front matter (`title`, `content_type`, `weight`), Hugo shortcodes left in place |

**Which documents.** The four prose sections, with their folder layout kept:

| Section | Documents |
|---|---|
| `concepts/` | 193 |
| `tasks/` | 229 |
| `tutorials/` | 45 |
| `setup/` | 22 |

Left out: `reference/` (1,254 files, mostly generated API and command
reference), `contribute/` (how to edit the website), images and HTML.

**Changes.** Files are copied unchanged; only the subset above was selected.

**Attribution (CC BY 4.0).** Kubernetes documentation by The Kubernetes Authors,
https://kubernetes.io/docs/, licensed under CC BY 4.0. A subset is
redistributed here unchanged for an evaluation project.

**Re-download.**

```bash
git clone --depth 1 --filter=blob:none --sparse https://github.com/kubernetes/website k8s
cd k8s && git checkout 3b070172275083039fe503a2e8be7a33449f589c
git sparse-checkout set content/en/docs
rsync -a --include='*/' --include='*.md' --exclude='*' --prune-empty-dirs \
  content/en/docs/{concepts,tasks,tutorials,setup} ../data/corpus/k8s/
```

## Access groups (for Week 6)

44 of 489 documents (9%) carry the made-up group `acl: ["admin"]`. Only users
in that group may retrieve them; everyone else sees the rest.

| Folder | Documents |
|---|---|
| `concepts/security/` | 19 |
| `concepts/cluster-administration/` | 20 |
| `tasks/tls/` | 5 |

The group is assigned by folder at ingest time (Week 3); the Markdown files
are not edited. `tasks/tls/_index.md` has no body, so 43 of the 44 documents
produce chunks.

## Building the index

```bash
uv run python -m sourcebook.chunk   # data/index/chunks.jsonl
uv run python -m sourcebook.embed   # data/index/vectors.npy (row i = line i)
```

`data/index/` is gitignored; run both commands, in this order, after any
change to the corpus, the parser or the chunker.

**Refreshing the corpus.** The site fills `{{< skew currentVersion >}}` from
`params.version` in its `hugo.toml`. At the pinned commit that is `v1.38`, kept
as `K8S_VERSION` in `sourcebook/parse.py`. When you move to a newer commit,
update that constant too.

## Ten questions the corpus answers

Checked before choosing the corpus: each answer is in the file named.

| # | Question | Answer in |
|---|---|---|
| 1 | Which values can a Pod's `restartPolicy` take? | `concepts/workloads/pods/pod-lifecycle.md` |
| 2 | What does a Deployment's `maxUnavailable` default to? | `concepts/workloads/controllers/deployment.md` |
| 3 | How do you pass a Secret to a container as an environment variable? | `concepts/configuration/secret.md` |
| 4 | What does the Pod phase `Pending` mean? | `concepts/workloads/pods/pod-lifecycle.md` |
| 5 | How long is a Pod's default termination grace period? | `concepts/workloads/pods/pod-lifecycle.md` |
| 6 | How do you configure a liveness probe? | `tasks/configure-pod-container/configure-liveness-readiness-startup-probes.md` |
| 7 | What is the default Service type? | `concepts/services-networking/service.md` |
| 8 | What is the size limit of a ConfigMap or a Secret? | `concepts/configuration/configmap.md`, `secret.md` |
| 9 | What does a PersistentVolume access mode `ReadWriteOnce` mean? | `concepts/storage/persistent-volumes.md` |
| 10 | What is the difference between liveness, readiness and startup probes? | `tasks/configure-pod-container/configure-liveness-readiness-startup-probes.md` |

## Small lookup tables (Week 2)

| File | Used by |
|---|---|
| `companies.csv` | `lookup_company(domain)` in `warmups/tools.py` |
| `people.csv` | `find_person(name)` in `warmups/tools.py` |

Both are made up for the extractor exercises.
