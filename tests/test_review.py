import unittest
from fleet.model import Grid, PickerRobot, Position
from fleet.navigation import MovementCoordinator

class ReviewTests(unittest.TestCase):
    def test_unavailable_robot_cannot_move(self):
        robot = PickerRobot('P', Position(0, 0), 100)
        robot.fault(0, 2, 1)
        target = Position(1, 0)
        self.assertEqual(MovementCoordinator(Grid(('C.',)), (robot,)).request_move(robot, target), 'ROBOT_UNAVAILABLE')
        with self.assertRaises(ValueError):
            robot.move(target)
