import unittest
import analyzer

LMS = """Develop an online Learning Management System (LMS) for colleges and universities. The system should include student registration, teacher login, course creation, video lectures, assignment submission, online examinations, automated grading, and student performance reports. The platform should support both web and Android devices. Students should be able to track their learning progress, download study materials, and receive notifications about assignments and examinations. Teachers should be able to upload learning materials, manage courses, evaluate assignments, and monitor student performance. The system should have secure authentication, role-based access for students and teachers, and an admin dashboard. The first version should be launched by 25 February 2027. The application should be affordable, easy to use, responsive, and capable of supporting multiple colleges."""

class AnalyzerRegressionTests(unittest.TestCase):
    def test_lms_deadline_platform_and_no_false_budget(self):
        result = analyzer.analyze_request(LMS)
        confirmed = [x["text"].lower() for x in result["confirmed"]]
        self.assertTrue(any("25 february 2027" in x for x in confirmed))
        self.assertIn("supported platforms: web, android", confirmed)
        self.assertFalse(any("budget mentioned" in x for x in confirmed))
        self.assertFalse(any(x == "web and android devices" for x in confirmed))
        for feature in ["student registration", "teacher login", "course creation", "video lectures", "assignment submission", "online examinations", "automated grading", "student performance reports", "secure authentication", "role-based access for students and teachers"]:
            self.assertTrue(any(feature in x for x in confirmed), feature)
        self.assertNotIn("Timeline", [x["field"] for x in result["missing"]])

    def test_currency_requires_amount(self):
        no_budget = analyzer.analyze_request("Create a responsive web app for local shops.")
        self.assertFalse(any(x["category"] == "Budget" for x in no_budget["confirmed"]))
        self.assertIn("Budget: To be confirmed", no_budget["brief"])
        result = analyzer.analyze_request("Build a shop website. Budget is Rs. 250000.")
        self.assertTrue(any(x["category"] == "Budget" and "250000" in x["text"] for x in result["confirmed"]))

    def test_active_deadline(self):
        result = analyzer.analyze_request("Build an e-commerce website. Launch website by 15 March 2027.")
        self.assertTrue(any("15 March 2027" in x["text"] for x in result["confirmed"]))

    def test_passive_deadline(self):
        result = analyzer.analyze_request("Create a booking app. It will be launched by 1 May 2027.")
        self.assertTrue(any("1 May 2027" in x["text"] for x in result["confirmed"]))

    def test_unknown_domain_keeps_capabilities(self):
        result = analyzer.analyze_request("Create a community garden coordination tool where members reserve plots, record watering schedules, report pests, share harvest availability, and receive reminders. Coordinators approve reservations and manage shared tools.")
        confirmed = [x["text"].lower() for x in result["confirmed"]]
        for term in ["reserve plots", "record watering schedules", "report pests", "share harvest availability", "receive reminders"]:
            self.assertTrue(any(term in x for x in confirmed), term)

if __name__ == "__main__":
    unittest.main(verbosity=2)
