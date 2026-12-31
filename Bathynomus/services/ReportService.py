import csv
from io import StringIO
from uuid import UUID

from Bathynomus.models.test_run.test_run import TestRun
from Bathynomus.services.TestRunService import TestRunService
from Bathynomus.utils.api.get_user_name import get_user_name

CSV_HEADINGS = ("Test case", "Version", "Priority", "Type", "Status", "Notes", "Run by", "Run on (UTC)")


def get_safe_text(text: str) -> str:
    """
    Stop a spreadsheet from running text as a formula

    Anybody who can write a test case or a note decides what is in the file, and somebody else opens it.
    """
    return f"'{text}" if text.lstrip().startswith(("=", "+", "-", "@")) or text.startswith(("\t", "\r")) else text


class ReportService:
    """Service to export the results of a test run. The figures come with the test run, see get_summary"""

    @staticmethod
    def get_file_name(test_run_id: UUID | str) -> str:
        """Name the file after the test run, without the characters that are not allowed in a file name"""
        title = TestRun.objects.values_list("title", flat=True).get(pk=test_run_id, is_deleted=False)
        safe_title = "".join(letter if letter.isalnum() else "-" for letter in title).strip("-")
        return f"{safe_title or 'test-run'}.csv"

    @staticmethod
    def get_csv(test_run_id: UUID | str) -> str:
        """Get the csv file, with one line for each test case"""
        file = StringIO()
        writer = csv.writer(file)
        writer.writerow(CSV_HEADINGS)
        for result in TestRunService.get_results(test_run_id):
            version = result.test_case_version
            writer.writerow([
                get_safe_text(version.title),
                version.version_number,
                version.get_priority_display(),
                version.get_automation_status_display(),
                result.get_status_display(),
                get_safe_text(result.notes),
                get_safe_text(get_user_name(result.executed_by) or ""),
                f"{result.executed_at:%Y-%m-%d %H:%M:%S}" if result.executed_at else "",
            ])

        # Excel only reads the file as UTF-8 when it starts with this
        return "\ufeff" + file.getvalue()
