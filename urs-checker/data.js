// Rule word lists (same as src/urs_checks.py) and invented sample URS documents. Kept as JSON so tests can compare them.
window.URS_DATA = {
 "rules": {
  "vague_terms": [
   "fast",
   "quick",
   "quickly",
   "user-friendly",
   "user friendly",
   "easy",
   "easily",
   "intuitive",
   "appropriate",
   "adequate",
   "sufficient",
   "scalable",
   "flexible",
   "robust",
   "reasonable",
   "as needed",
   "as required",
   "where possible",
   "future",
   "modern",
   "efficient",
   "seamless"
  ],
  "weak_modals": [
   "should",
   "may",
   "could",
   "might",
   "would"
  ],
  "stopwords": [
   "a",
   "an",
   "and",
   "are",
   "as",
   "at",
   "be",
   "by",
   "can",
   "for",
   "from",
   "in",
   "into",
   "is",
   "it",
   "its",
   "of",
   "on",
   "or",
   "shall",
   "system",
   "that",
   "the",
   "to",
   "when",
   "which",
   "with"
  ],
  "near_duplicate_threshold": 0.5,
  "expected_topics": {
   "audit_trail": [
    "audit trail",
    "audit log"
   ],
   "electronic_signature": [
    "electronic signature",
    "electronically signed",
    "e-signature"
   ],
   "access_control": [
    "access",
    "permission"
   ],
   "version_control": [
    "version"
   ],
   "data_migration": [
    "migrat"
   ],
   "backup_restore": [
    "backup",
    "back up",
    "back-up",
    "restore",
    "restoration",
    "disaster recovery"
   ],
   "retention": [
    "retention",
    "archive",
    "archiving",
    "archival"
   ]
  }
 },
 "samples": [
  {
   "id": "sharepoint",
   "name": "SharePoint URS, weak (17)",
   "rows": [
    {
     "req_id": "URS-001",
     "requirement_text": "The system shall allow authorised users to upload controlled documents to a GxP library."
    },
    {
     "req_id": "URS-002",
     "requirement_text": "The system shall require document type, document owner and effective date to be entered before a document can be saved to a GxP library."
    },
    {
     "req_id": "URS-003",
     "requirement_text": "The system shall maintain the version history of every document and prevent standard users from deleting previous versions."
    },
    {
     "req_id": "URS-004",
     "requirement_text": "The system shall keep an audit trail that records the user, the date and time, and the action for every creation, modification and deletion of a document."
    },
    {
     "req_id": "URS-005",
     "requirement_text": "The system shall be fast when users open documents."
    },
    {
     "req_id": "URS-006",
     "requirement_text": "The system shall be user-friendly."
    },
    {
     "req_id": "URS-007",
     "requirement_text": "The system shall restrict access to each GxP library to users who belong to an approved access group."
    },
    {
     "req_id": "URS-008",
     "requirement_text": "The system shall capture the signer's name, the date and time, and the meaning of the signature (review or approval) each time a document is electronically signed."
    },
    {
     "req_id": "URS-009",
     "requirement_text": "The system shall retain the metadata and version history of every document migrated from the on-premises sites, with no document lost or altered."
    },
    {
     "req_id": "URS-010",
     "requirement_text": "The system shall allow users to search documents by title, document type and owner."
    },
    {
     "req_id": "URS-011",
     "requirement_text": "The system shall be scalable to support future business needs."
    },
    {
     "req_id": "URS-012",
     "requirement_text": "The system shall keep every earlier version of a document and stop standard users from removing them."
    },
    {
     "req_id": "URS-013",
     "requirement_text": "The system shall allow users to permanently delete any version of a document."
    },
    {
     "req_id": "URS-014",
     "requirement_text": "The system shall display the approval status of each document, shall notify the document owner by email when approval is complete and shall produce a monthly report of documents awaiting approval."
    },
    {
     "req_id": "URS-015",
     "requirement_text": "The system should notify reviewers by email when a document is assigned to them."
    },
    {
     "req_id": "URS-016",
     "requirement_text": "The system shall support the file types used in the quality system (PDF, DOCX, XLSX, etc.)."
    },
    {
     "req_id": "URS-017",
     "requirement_text": "The system shall allow authorised users to upload controlled documents into a GxP library."
    }
   ]
  },
  {
   "id": "lims",
   "name": "LIMS URS, mixed (10)",
   "rows": [
    {
     "req_id": "LIMS-001",
     "requirement_text": "The system shall assign a unique ID to each sample when it is received."
    },
    {
     "req_id": "LIMS-002",
     "requirement_text": "The system shall let analysts enter test results quickly."
    },
    {
     "req_id": "LIMS-003",
     "requirement_text": "The system shall compare each result with its approved specification limits and shall flag any result outside them."
    },
    {
     "req_id": "LIMS-004",
     "requirement_text": "The system should prevent an analyst from approving their own result."
    },
    {
     "req_id": "LIMS-005",
     "requirement_text": "The system shall record the user, date and time, old value, new value and reason in an audit trail for every change to a result."
    },
    {
     "req_id": "LIMS-006",
     "requirement_text": "The system shall restrict access to result approval to users with the reviewer role."
    },
    {
     "req_id": "LIMS-007",
     "requirement_text": "The system shall import results from laboratory instruments such as balances and pH meters."
    },
    {
     "req_id": "LIMS-008",
     "requirement_text": "Sample labels are printed at receipt."
    },
    {
     "req_id": "LIMS-009",
     "requirement_text": "The system shall record the user, date and time, old value, new value and reason in the audit log for each change to a result."
    },
    {
     "req_id": "LIMS-010",
     "requirement_text": "The system shall restore all sample and result records from backup within 8 hours of a failure."
    }
   ]
  },
  {
   "id": "clear",
   "name": "Document URS, clear (8)",
   "rows": [
    {
     "req_id": "DOC-001",
     "requirement_text": "The system shall record the user, date and time, and action in an audit trail each time a document is created, changed or deleted."
    },
    {
     "req_id": "DOC-002",
     "requirement_text": "The system shall require an electronic signature with the signer's name, date and time, and meaning before a document becomes effective."
    },
    {
     "req_id": "DOC-003",
     "requirement_text": "The system shall deny access to a controlled library to any user who is not in its approved group."
    },
    {
     "req_id": "DOC-004",
     "requirement_text": "The system shall assign a new version number each time an approved document is changed."
    },
    {
     "req_id": "DOC-005",
     "requirement_text": "The system shall keep the original author and creation date of every migrated document."
    },
    {
     "req_id": "DOC-006",
     "requirement_text": "The system shall restore all controlled documents from backup within 24 hours of a failure."
    },
    {
     "req_id": "DOC-007",
     "requirement_text": "The system shall block deletion of a controlled document until its 10-year retention period has ended."
    },
    {
     "req_id": "DOC-008",
     "requirement_text": "The system shall open a 10 MB PDF document within 5 seconds for 95 of 100 attempts on the site network."
    }
   ]
  }
 ]
};
