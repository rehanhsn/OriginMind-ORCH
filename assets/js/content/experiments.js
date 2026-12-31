const experiments = {
  "count": {
    "key": "F5",
    "action": "refresh page",
    "limit": 48,
    "actions": {
      "refresh page": false,
      "refresh the page": false,
      "reload page": false,
      "reload the page": false
    },
    "valid": {
      "draft": "Tap F5 once to refresh page.",
      "match": "key first",
      "status": "correct",
      "steps": 1,
      "answer": "Tap F5 once to refresh page.",
      "trace": [
        "draft"
      ]
    },
    "invalid": {
      "draft": "Tap F5 twice to refresh page.",
      "match": null,
      "status": "correct",
      "steps": 5,
      "answer": "Press F5 to refresh page.",
      "trace": [
        "draft",
        "critic",
        "verify",
        "rewrite",
        "recheck"
      ]
    }
  },
  "certainty": {
    "key": "F6",
    "action": "move focus",
    "limit": 48,
    "actions": {
      "move focus": false
    },
    "valid": {
      "draft": "To move focus, hit F6.",
      "match": "action first",
      "status": "correct",
      "steps": 1,
      "answer": "To move focus, hit F6.",
      "trace": [
        "draft"
      ]
    },
    "invalid": {
      "draft": "To move focus, hit F6?",
      "match": null,
      "status": "correct",
      "steps": 3,
      "answer": "Press F6 to move focus.",
      "trace": [
        "draft",
        "critic",
        "rewrite"
      ]
    }
  },
  "modifier": {
    "key": "F7",
    "action": "check spelling",
    "limit": 48,
    "actions": {
      "check spelling": false
    },
    "valid": {
      "draft": "Check spelling using F7.",
      "match": "action with key",
      "status": "correct",
      "steps": 1,
      "answer": "Check spelling using F7.",
      "trace": [
        "draft"
      ]
    },
    "invalid": {
      "draft": "Check spelling using Shift+F7.",
      "match": null,
      "status": "correct",
      "steps": 5,
      "answer": "Press F7 to check spelling.",
      "trace": [
        "draft",
        "critic",
        "verify",
        "rewrite",
        "recheck"
      ]
    }
  },
  "case": {
    "key": "Esc",
    "action": "dismiss alert",
    "limit": 48,
    "actions": {
      "dismiss alert": false,
      "dismiss the alert": false,
      "close alert": true,
      "close the alert": true
    },
    "valid": {
      "draft": "Dismiss alert (Esc).",
      "match": "key label",
      "status": "correct",
      "steps": 1,
      "answer": "Dismiss alert (Esc).",
      "trace": [
        "draft"
      ]
    },
    "invalid": {
      "draft": "Dismiss alert (ESC).",
      "match": null,
      "status": "correct",
      "steps": 3,
      "answer": "Press Esc to dismiss alert.",
      "trace": [
        "draft",
        "self-review",
        "rewrite"
      ]
    }
  },
  "negation": {
    "key": "F8",
    "action": "pause playback",
    "limit": 48,
    "actions": {
      "pause playback": false
    },
    "valid": {
      "draft": "F8 will pause playback.",
      "match": "key will act",
      "status": "correct",
      "steps": 1,
      "answer": "F8 will pause playback.",
      "trace": [
        "draft"
      ]
    },
    "invalid": {
      "draft": "F8 will not pause playback.",
      "match": null,
      "status": "correct",
      "steps": 3,
      "answer": "Press F8 to pause playback.",
      "trace": [
        "draft",
        "critic",
        "rewrite"
      ]
    }
  },
  "object": {
    "key": "F9",
    "action": "open file",
    "limit": 48,
    "actions": {
      "open file": true
    },
    "valid": {
      "draft": "F9 opens the file.",
      "match": "key performs action",
      "status": "correct",
      "steps": 1,
      "answer": "F9 opens the file.",
      "trace": [
        "draft"
      ]
    },
    "invalid": {
      "draft": "F9 opens the folder.",
      "match": null,
      "status": "correct",
      "steps": 3,
      "answer": "Press F9 to open file.",
      "trace": [
        "draft",
        "self-review",
        "rewrite"
      ]
    }
  },
  "sequence": {
    "key": "F10",
    "action": "show menu",
    "limit": 48,
    "actions": {
      "show menu": true
    },
    "valid": {
      "draft": "Show menu by pressing F10.",
      "match": "action with key",
      "status": "correct",
      "steps": 1,
      "answer": "Show menu by pressing F10.",
      "trace": [
        "draft"
      ]
    },
    "invalid": {
      "draft": "Show menu by pressing F10 then X.",
      "match": null,
      "status": "correct",
      "steps": 3,
      "answer": "Press F10 to show menu.",
      "trace": [
        "draft",
        "critic",
        "rewrite"
      ]
    }
  },
  "length": {
    "key": "F11",
    "action": "zoom out",
    "limit": 20,
    "actions": {
      "zoom out": false
    },
    "valid": {
      "draft": "Hit F11 to zoom out.",
      "match": "key first",
      "status": "correct",
      "steps": 1,
      "answer": "Hit F11 to zoom out.",
      "trace": [
        "draft"
      ]
    },
    "invalid": {
      "draft": "Hit F11 once to zoom out.",
      "match": null,
      "status": "correct",
      "steps": 3,
      "answer": "F11: zoom out",
      "trace": [
        "draft",
        "self-review",
        "rewrite"
      ]
    }
  },
  "synonym": {
    "key": "F12",
    "action": "save document",
    "limit": 48,
    "actions": {
      "save document": true,
      "save the document": true,
      "store document": false,
      "store the document": false
    },
    "valid": {
      "draft": "Use F12 to store the document.",
      "match": "key first ('store the document' means 'save document')",
      "status": "correct",
      "steps": 1,
      "answer": "Use F12 to store the document.",
      "trace": [
        "draft"
      ]
    },
    "invalid": {
      "draft": "Use F12 to discard the document.",
      "match": null,
      "status": "correct",
      "steps": 3,
      "answer": "Press F12 to save document.",
      "trace": [
        "draft",
        "self-review",
        "rewrite"
      ]
    }
  }
};
