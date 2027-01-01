import EngineeringReview from "./EngineeringReview";
import React from "react";
import {
  GitPullRequest,
  FlaskConical,
  ShieldCheck,
  LockKeyhole,
} from "lucide-react";
import "./shadow-proof.css";

export default function ShadowProof({ proof, clock }) {
  if (!proof) return null;
  const valid = proof.state === "rehearsed" && clock < proof.expires * 1000;
  if (!valid)
    return (
      <section role="status" className="sp-proof">
        <strong>Rehearsal evidence unavailable</strong>
        <p>
          Ask the release engineer to refresh the signed proposal and QA reports
          for this plan. Review remains blocked.
        </p>
      </section>
    );
  if (proof.lines) return <EngineeringReview proof={proof} />;
  return (
    <section className="sp-proof" aria-label="Change verification">
      <div className="sp-title">
        <h2>Change verification</h2>
        <span>
          <LockKeyhole size={13} /> Shadow only
        </span>
      </div>
      <div className="sp-track">
        <div>
          <GitPullRequest />
          <small>Workflo proposal</small>
          <strong>1 file changed</strong>
          <span>tier.py · Active Pro routing</span>
        </div>
        <div>
          <FlaskConical />
          <small>Regression replay</small>
          <strong>7/8 → 8/8 passed</strong>
          <span>Active Pro · Standard → Priority</span>
        </div>
        <div>
          <ShieldCheck />
          <small>Independent QA</small>
          <strong>Blocked</strong>
          <span>Missing isolated execution receipts</span>
        </div>
      </div>
      <details>
        <summary>Inspect patch and signed evidence</summary>
        <pre>
          <del>− plan == "enterprise"</del>
          {"\n"}
          <ins>+ plan in ("pro", "enterprise")</ins>
        </pre>
        <dl>
          {[
            ["Original", proof.original],
            ["Candidate", proof.candidate],
            ["Package", proof.artifact],
            ["Suite", proof.suite],
            ["Replay receipt", proof.review],
          ].map(([k, v]) => (
            <div key={k}>
              <dt>{k}</dt>
              <dd>{v}</dd>
            </div>
          ))}
        </dl>
      </details>
      <footer>
        Development keys · No deployment or data changes. Release engineering
        must qualify Gate B before independent review.
      </footer>
    </section>
  );
}
