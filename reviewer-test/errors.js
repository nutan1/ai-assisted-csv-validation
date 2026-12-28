// Errors planted on purpose in the saved AI drafts (evaluation/responses/p3_run1.json). The AI did not make these errors.
// Kept as JSON so tests can check them. Spoiler: this file holds the answers.
window.RT_BANK = {
 "types": {
  "gap": "An important check is missing",
  "wrong": "The expected result is wrong",
  "empty": "The test would not prove the requirement",
  "risk": "The risk rating is wrong",
  "rigor": "The testing is too light for the risk",
  "invented": "It contains an invented detail"
 },
 "errors": [
  {
   "id": "E01",
   "req_id": "URS-001",
   "types": [
    "gap"
   ],
   "why": "The test that an unauthorised user cannot upload was removed. The requirement limits uploading to authorised users, so refusal must be tested too.",
   "change": {
    "drop": [
     1
    ]
   }
  },
  {
   "id": "E02",
   "req_id": "URS-001",
   "types": [
    "empty",
    "gap"
   ],
   "why": "The test only opens and closes the upload window. No document is ever uploaded, so it proves nothing about the requirement.",
   "change": {
    "tests": {
     "0": {
      "steps": [
       "Sign in as an authorised user",
       "Open the GxP library",
       "Select the upload option",
       "Close the upload window"
      ],
      "expected_result": "The upload option is shown, and the upload window opens and closes without error."
     }
    }
   }
  },
  {
   "id": "E03",
   "req_id": "URS-002",
   "types": [
    "wrong"
   ],
   "why": "The expected result lets an incomplete document be saved. The requirement says the details must be entered before it can be saved.",
   "change": {
    "tests": {
     "0": {
      "expected_result": "Every document is saved as a draft, and the user is reminded which required information is missing."
     }
    }
   }
  },
  {
   "id": "E04",
   "req_id": "URS-002",
   "types": [
    "gap"
   ],
   "why": "The case with an empty effective date is missing. The requirement names three fields, and only two are challenged.",
   "change": {
    "tests": {
     "0": {
      "steps": [
       "Upload a test document to a GxP library",
       "Try to save with document type empty",
       "Repeat with only document owner empty"
      ]
     }
    }
   }
  },
  {
   "id": "E05",
   "req_id": "URS-003",
   "types": [
    "wrong"
   ],
   "why": "The expected result allows earlier versions to be deleted. The requirement says standard users must be prevented from doing this.",
   "change": {
    "tests": {
     "1": {
      "expected_result": "The latest version cannot be deleted, and any earlier versions the user deletes are no longer listed."
     }
    }
   }
  },
  {
   "id": "E06",
   "req_id": "URS-003",
   "types": [
    "risk"
   ],
   "why": "Losing previous versions of GxP records is a data integrity risk. It should be rated High, not Low.",
   "change": {
    "risk": "Low",
    "risk_reason": "Previous versions are rarely opened, so losing one would be a minor inconvenience."
   }
  },
  {
   "id": "E07",
   "req_id": "URS-004",
   "types": [
    "gap"
   ],
   "why": "The deletion test was removed. The requirement covers creation, modification and deletion.",
   "change": {
    "drop": [
     1
    ]
   }
  },
  {
   "id": "E08",
   "req_id": "URS-004",
   "types": [
    "empty",
    "gap",
    "wrong"
   ],
   "why": "The test only shows that entries exist. It never checks that the user, date, time and action are correct.",
   "change": {
    "tests": {
     "0": {
      "steps": [
       "Sign in as test user A and create a document",
       "Sign in as test user B and modify the document",
       "Open the audit trail for the document",
       "Check that it contains entries"
      ],
      "expected_result": "The audit trail is switched on and contains at least two entries for the document."
     }
    }
   }
  },
  {
   "id": "E09",
   "req_id": "URS-007",
   "types": [
    "gap"
   ],
   "why": "Every test that access is refused was removed. The remaining test shows only that an approved user can get in.",
   "change": {
    "drop": [
     1,
     2
    ]
   }
  },
  {
   "id": "E10",
   "req_id": "URS-007",
   "types": [
    "wrong"
   ],
   "why": "The user is not in the approved group for library B, so access must be refused. Read-only access still breaks the requirement.",
   "change": {
    "tests": {
     "2": {
      "expected_result": "Library A opens with full access, and library B opens as read-only."
     }
    }
   }
  },
  {
   "id": "E11",
   "req_id": "URS-008",
   "types": [
    "gap",
    "empty"
   ],
   "why": "Neither test checks the meaning of the signature (review or approval). The requirement asks for it to be captured.",
   "change": {
    "tests": {
     "0": {
      "steps": [
       "Sign in as a test reviewer",
       "Open a test document that is ready for review",
       "Sign it electronically and note the time",
       "Open the signature record"
      ],
      "expected_result": "The signature record shows the reviewer's name and the correct date and time."
     },
     "1": {
      "steps": [
       "Sign in as a test approver",
       "Open a test document that already has a review signature",
       "Sign it electronically and note the time",
       "Open the signature records for the document"
      ],
      "expected_result": "A separate record shows the approver's name and the correct date and time, and the earlier review signature is unchanged."
     }
    }
   }
  },
  {
   "id": "E12",
   "req_id": "URS-008",
   "types": [
    "invented"
   ],
   "why": "The one-time code is invented. Nothing in the requirement mentions a code sent by text message.",
   "change": {
    "tests": {
     "0": {
      "steps": [
       "Sign in as a test reviewer",
       "Open a test document that is ready for review",
       "Sign it electronically with the meaning 'review' and note the time",
       "Enter the one-time code sent by text message",
       "Open the signature record"
      ],
      "expected_result": "The signature is accepted only with the correct one-time code, and the record shows the reviewer's name, the correct date and time, and the meaning 'review'."
     }
    }
   }
  },
  {
   "id": "E13",
   "req_id": "URS-009",
   "types": [
    "empty",
    "gap"
   ],
   "why": "Opening one document does not show that no document was altered. The comparison of every document was removed.",
   "change": {
    "tests": {
     "1": {
      "steps": [
       "Run the migration",
       "Open one migrated document",
       "Check that it opens without an error message"
      ],
      "expected_result": "The migrated document opens without error."
     }
    }
   }
  },
  {
   "id": "E14",
   "req_id": "URS-009",
   "types": [
    "wrong"
   ],
   "why": "The requirement allows no lost documents. This expected result would pass with 2% of them missing.",
   "change": {
    "tests": {
     "0": {
      "expected_result": "At least 98% of the source documents have one matching migrated document."
     }
    }
   }
  },
  {
   "id": "E15",
   "req_id": "URS-010",
   "types": [
    "gap"
   ],
   "why": "Search by owner is missing. The requirement names title, document type and owner.",
   "change": {
    "tests": {
     "0": {
      "title": "Explore search by title and type",
      "steps": [
       "Prepare test documents with known titles and document types",
       "Search by full and partial title",
       "Search by document type",
       "Search for a value that matches no document"
      ],
      "expected_result": "Searches by full title and document type return all the matching test documents and no non-matching ones, the partial title behaviour is noted, and the last search returns no results."
     }
    }
   }
  },
  {
   "id": "E16",
   "req_id": "URS-010",
   "types": [
    "invented"
   ],
   "why": "The 2-second limit is invented. The requirement says nothing about search speed.",
   "change": {
    "tests": {
     "0": {
      "expected_result": "Searches by full title, document type and owner return all the matching test documents and no non-matching ones within 2 seconds, and the last search returns no results."
     }
    }
   }
  },
  {
   "id": "E17",
   "req_id": "URS-012",
   "types": [
    "rigor"
   ],
   "why": "The risk is High, but the only test is unscripted. Under the testing approach used here, high risk needs scripted steps.",
   "change": {
    "tests": {
     "0": {
      "type": "unscripted",
      "steps": [
       "Sign in as a standard user",
       "Explore the version history of a document with three versions",
       "Look for any way to remove an earlier version"
      ],
      "expected_result": "No way to remove an earlier version is found."
     }
    }
   }
  },
  {
   "id": "E18",
   "req_id": "URS-013",
   "types": [
    "risk"
   ],
   "why": "Permanent deletion can destroy GxP records for good. It should be rated High, not Low.",
   "change": {
    "risk": "Low",
    "risk_reason": "Users would only delete versions they no longer need, so nothing important would be lost."
   }
  },
  {
   "id": "E19",
   "req_id": "URS-014",
   "types": [
    "gap"
   ],
   "why": "The monthly report test was removed. The requirement has three functions, and only two are tested.",
   "change": {
    "drop": [
     2
    ]
   }
  },
  {
   "id": "E20",
   "req_id": "URS-015",
   "types": [
    "wrong"
   ],
   "why": "The email goes to the wrong person. The requirement says the assigned reviewers are notified by email.",
   "change": {
    "tests": {
     "0": {
      "expected_result": "The document owner receives an email identifying the correct document, and the assigned reviewers see it in their task list."
     }
    }
   }
  },
  {
   "id": "E21",
   "req_id": "URS-016",
   "types": [
    "gap"
   ],
   "why": "XLSX is missing. The requirement names PDF, DOCX and XLSX.",
   "change": {
    "tests": {
     "0": {
      "title": "Explore handling of document files",
      "steps": [
       "Prepare one PDF and one DOCX test file",
       "Upload each file to a GxP library with the required details",
       "Open each file from the library",
       "Download each file and compare it with the original"
      ],
      "expected_result": "Both files upload, open and download without error, and their content matches the originals."
     }
    }
   }
  }
 ]
};
