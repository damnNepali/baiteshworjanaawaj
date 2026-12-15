from django.db import transaction

from issues import services as issue_services
from issues.models import AuditLog, IssueUpdate, Status


@transaction.atomic
def add_response(issue, representative, form):
    """Same structure for every representative. First response moves VERIFIED -> ACKNOWLEDGED."""
    response = form.save(commit=False)
    response.issue = issue
    response.representative = representative
    response.save()
    AuditLog.objects.create(actor=representative.user, action='response.added', issue=issue,
                            detail=f'{representative.name}')
    if issue.status == Status.VERIFIED:
        issue_services.change_status(issue, Status.ACKNOWLEDGED, representative.user,
                                     note=response.response[:200], kind=IssueUpdate.Kind.RESPONSE,
                                     title=f'प्रतिक्रिया: {representative.name}',
                                     title_en=f'Response: {representative.name}')
    else:
        IssueUpdate.objects.create(issue=issue, kind=IssueUpdate.Kind.RESPONSE,
                                   title=f'प्रतिक्रिया: {representative.name}',
                                   title_en=f'Response: {representative.name}',
                                   description=response.response[:200], status=issue.status,
                                   created_by=representative.user)
        from notifications.services import notify_reporter
        notify_reporter(issue, 'प्रतिनिधिको प्रतिक्रिया', 'A representative responded',
                        f'{representative.name} ({representative.position})', f'{representative.name} ({representative.position})')
    return response
