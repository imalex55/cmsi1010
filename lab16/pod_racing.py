from dataclasses import dataclass
from typing import Callable

@dataclass
class Pod:
    name: str
    velocity_at: Callable[[float], float]

    def trajectory(self, total_time, dt):
        if dt <= 0:
            raise ValueError("dt must be positive")

        distance = 0.0
        points = [(0.0, 0.0)]
        t = 0.0
        while t < total_time:
            t_plus_dt = min(t + dt, total_time)
            v_t = self.velocity_at(t)
            v_t_plus_dt = self.velocity_at(t_plus_dt)
            distance += ((v_t + v_t_plus_dt) / 2) * (t_plus_dt - t)
            points.append((t_plus_dt, distance))
            t = t_plus_dt
        return points

    
racers = [
    Pod("Solid Performer", lambda t: t if t < 20 else 20),
    Pod("Slow Starter", lambda t: 0 if t < 30 else min(25, (t - 30) / 2)),
    Pod("To Infinity and Beyond", lambda t: t * 0.75),
    Pod("Jerky", lambda t: 15 if (t // 10) % 2 == 0 else -5),
    Pod("Usain Bolt", lambda t: 9.5 * t if t < 12.3/9.5 else 12.3),
    Pod("Electric Scooter", lambda t: 1.1 * t  if t < 7 else 6.7)
    ]


def print_trajectories(pods, total_time, dt):
    for pod in pods:
        print(f"Trajectory for {pod.name}:")
        for t, d in pod.trajectory(total_time, dt):
            print(f"  At t={t}s: {d}m")
        print()


import matplotlib.pyplot as plt

def plot_trajectories(pods, total_time, dt):
    plt.figure(figsize=(12, 8))
    for pod in pods:
        times, distances = zip(*pod.trajectory(total_time, dt))
        plt.plot(times, distances, label=pod.name)
    plt.xlabel("Time (s)")
    plt.ylabel("Distance (m)")
    plt.title("Pod Racing Trajectories")
    plt.legend()
    plt.grid()
    plt.show()


plot_trajectories(racers, 2, 0.05)

