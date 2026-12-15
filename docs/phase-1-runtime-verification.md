# Phase 1 — Runtime Verification Report



**Verification date:** 2026-12-15

**Environment:** FastAPI + PostgreSQL

**Database:** `url_shortener`

**Result:** All recorded manual runtime checks passed.



> This report documents manual runtime verification. It does not replace automated testing, a security audit, or production-readiness testing.



## 1. Environment and startup



| Check | Result |

|---|---|

| FastAPI startup | Passed |

| Health endpoint (`GET /health`) | Passed |

| PostgreSQL connectivity | Passed |

| Database selection | `url_shortener` |

| Swagger UI (`/docs`) | Passed |

| FastAPI restart | Passed |



## 2. Authentication



| Scenario | Result |

|---|---|

| New account registration | `201 Created` |

| Duplicate email registration | `409 Conflict` |

| Original account login | `200 OK` |

| Second test account login | `200 OK` |

| JWT-protected endpoint access | Passed |



## 3. Link lifecycle



| Scenario | Result |

|---|---|

| Create short link | `201 Created` |

| Redirect active link | `307 Temporary Redirect` |

| Redirect hit counting | Passed; hit count reached 3 |

| Access expired link | `410 Gone` |

| Delete expired link | `204 No Content` |

| Access deleted link | `404 Not Found` |



## 4. Ownership protection



Two separate accounts were used.



| Scenario | Result |

|---|---|

| Second account retrieves first account's link | `403 Forbidden` |

| Second account attempts to delete first account's link | `403 Forbidden` |

| Original owner retrieves their own link | `200 OK` |



The API correctly enforced link ownership.



## 5. PostgreSQL persistence



Database record counts were checked before and after restarting FastAPI.



| Value | Before | After |

|---|---:|---:|

| Database | `url_shortener` | `url_shortener` |

| Users | 2 | 2 |

| Short links | 1 | 1 |



After restarting FastAPI:



- Original link metadata remained accessible.

- Original destination and timestamps remained unchanged.

- Hit count remained 3.

- Statistics returned the expected values.

- Redirect functionality continued working.



### Statistics after restart



```json

{

  "total_links": 1,

  "active_links": 1,

  "expired_links": 0,

  "total_hits": 3

}

```



## 6. Security cleanup — required



During testing, plaintext account passwords and JWT bearer tokens were exposed while sharing Swagger request output. Treat them as compromised.



- [ ] Change the original account password.

- [ ] Change the second test account password, or remove the account if it is no longer required.

- [ ] Generate a new strong `JWT_SECRET_KEY`.

- [ ] Update the local `.env` privately.

- [ ] Restart FastAPI after rotating the signing key.

- [ ] Log in again and verify that fresh JWT authentication works.

- [ ] Confirm `.env` is excluded from Git.

- [ ] Check repository history for accidentally committed credentials.

- [ ] Remove exposed credentials from retained logs or shared artifacts where possible.



**Security status:** Cleanup is pending verification. Do not mark these items complete until the actions have actually been performed.



Never share passwords, JWT tokens, authorization headers, or generated cURL commands when requesting troubleshooting assistance.



## 7. Verification conclusion



All recorded manual runtime checks passed against the local PostgreSQL-backed application.



This verification does not establish production readiness.



### Gate before the next development phase



1. Complete the security cleanup checklist.

2. Confirm the new JWT signing key is active.

3. Authenticate again using a fresh token.

4. Run the complete automated test suite.

5. Record the actual test results.



**Phase 1 runtime verification: Passed.**



**Security cleanup: Pending.**



**Next development phase: Not yet started.**
