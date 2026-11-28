import { useState } from 'react';
import { useParams } from 'react-router-dom';
import { FinalReportSheet } from '@/features/reports/FinalReportSheet';
import { AssignmentReportContent } from '@/features/reports/AssignmentReportPage';
import { Button } from '@/ui/Button';
import { AssignmentPartPage } from '../AssignmentPartPage';
import { useAssignmentShell } from '../shell';

export function ReportPart() {
  const { assignmentId = '' } = useParams();
  const assignment = useAssignmentShell();
  const [sheet, setSheet] = useState({ open: false, session: 0 });
  const canDeliver = assignment?.status === 'completed' && assignment.permissions.deliver_report;
  return (
    <AssignmentPartPage
      part="report"
      kind="worksheet"
      action={
        canDeliver ? (
          <Button
            appearance="primary"
            text="Stel het eindrapport op"
            onClick={() => setSheet((current) => ({ open: true, session: current.session + 1 }))}
          />
        ) : undefined
      }
    >
      <AssignmentReportContent assignmentId={assignmentId} />
      {canDeliver && assignment ? (
        <FinalReportSheet
          open={sheet.open}
          session={sheet.session}
          assignmentId={assignmentId}
          version={assignment.version}
          sharedWithClient={Boolean(assignment.shared_with_client_at)}
          onClose={() => setSheet((current) => ({ ...current, open: false }))}
          onIssued={() => setSheet((current) => ({ ...current, open: false }))}
        />
      ) : null}
    </AssignmentPartPage>
  );
}
