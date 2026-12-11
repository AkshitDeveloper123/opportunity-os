"use client";

import React, { useEffect, useState } from "react";
import { CheckSquare, Plus, Trash2, CheckCircle2, Circle } from "lucide-react";
import { apiFetch, ApiError } from "@/lib/api";
import type { TaskItem } from "@/lib/types";
import { formatDateDisplay } from "@/lib/utils";
import { useToast } from "@/components/ui/toast";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Select } from "@/components/ui/select";
import { Badge } from "@/components/ui/badge";
import { Card, CardContent } from "@/components/ui/card";
import { EmptyState } from "@/components/ui/empty-state";
import { CardListSkeleton } from "@/components/ui/loading-skeleton";

export default function TasksPage() {
  const { pushToast } = useToast();
  const [tasks, setTasks] = useState<TaskItem[]>([]);
  const [statusFilter, setStatusFilter] = useState("all");
  const [priorityFilter, setPriorityFilter] = useState("all");
  const [sort, setSort] = useState("due_at");
  const [loading, setLoading] = useState(true);

  const [newTitle, setNewTitle] = useState("");
  const [newPriority, setNewPriority] = useState<"low" | "medium" | "high" | "urgent">("medium");
  const [newCategory, setNewCategory] = useState("prep");
  const [newDue, setNewDue] = useState("");
  const [newMins, setNewMins] = useState("60");
  const [subtaskDrafts, setSubtaskDrafts] = useState<Record<string, string>>({});

  useEffect(() => {
    let active = true;
    const params = new URLSearchParams({ sort });
    if (statusFilter !== "all") params.set("status", statusFilter);
    if (priorityFilter !== "all") params.set("priority", priorityFilter);

    apiFetch<TaskItem[]>(`/api/v1/tasks?${params.toString()}`)
      .then((res) => {
        if (active) setTasks(res);
      })
      .catch(() => {})
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => {
      active = false;
    };
  }, [statusFilter, priorityFilter, sort]);

  const handleCreateTask = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!newTitle.trim()) return;
    try {
      const created = await apiFetch<TaskItem>("/api/v1/tasks", {
        method: "POST",
        body: JSON.stringify({
          title: newTitle.trim(),
          priority: newPriority,
          category: newCategory,
          due_at: newDue ? new Date(`${newDue}T00:00:00Z`).toISOString() : null,
          is_date_only: Boolean(newDue),
          estimated_minutes: newMins ? Number(newMins) : null,
        }),
      });
      setTasks((prev) => [created, ...prev]);
      setNewTitle("");
      setNewDue("");
      pushToast({ title: "Task created", tone: "success" });
    } catch (err) {
      pushToast({
        title: "Could not create task",
        description: err instanceof ApiError ? err.detail : "Try again.",
        tone: "error",
      });
    }
  };

  const handleToggleDone = async (task: TaskItem) => {
    const nextStatus = task.status === "done" ? "todo" : "done";
    try {
      const updated = await apiFetch<TaskItem>(`/api/v1/tasks/${task.id}`, {
        method: "PATCH",
        body: JSON.stringify({ status: nextStatus }),
      });
      setTasks((prev) => prev.map((t) => (t.id === task.id ? updated : t)));
    } catch {
      pushToast({ title: "Could not update task", tone: "error" });
    }
  };

  const handleDeleteTask = async (id: string) => {
    try {
      await apiFetch(`/api/v1/tasks/${id}`, { method: "DELETE" });
      setTasks((prev) => prev.filter((t) => t.id !== id));
      pushToast({ title: "Task deleted", tone: "info" });
    } catch {
      pushToast({ title: "Delete failed", tone: "error" });
    }
  };

  const handleAddSubtask = async (taskId: string) => {
    const title = (subtaskDrafts[taskId] || "").trim();
    if (!title) return;
    try {
      const updated = await apiFetch<TaskItem>(`/api/v1/tasks/${taskId}/subtasks`, {
        method: "POST",
        body: JSON.stringify({ title }),
      });
      setTasks((prev) => prev.map((t) => (t.id === taskId ? updated : t)));
      setSubtaskDrafts((prev) => ({ ...prev, [taskId]: "" }));
    } catch {
      pushToast({ title: "Could not add subtask", tone: "error" });
    }
  };

  const handleToggleSubtask = async (taskId: string, subId: string) => {
    try {
      const updated = await apiFetch<TaskItem>(
        `/api/v1/tasks/${taskId}/subtasks/${subId}/toggle`,
        { method: "POST" }
      );
      setTasks((prev) => prev.map((t) => (t.id === taskId ? updated : t)));
    } catch {
      pushToast({ title: "Could not toggle subtask", tone: "error" });
    }
  };

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold tracking-tight">Tasks & Subtasks</h1>
        <p className="text-sm text-[var(--ink-muted)] mt-1">
          Organise preparation checklists, deadlines, and effort estimates.
        </p>
      </div>

      {/* Add Task Bar */}
      <Card>
        <CardContent className="p-4">
          <form onSubmit={handleCreateTask} className="grid gap-3 sm:grid-cols-6">
            <Input
              className="sm:col-span-2"
              placeholder="New task title (e.g. Build hackathon pitch deck)"
              aria-label="New task title"
              required
              value={newTitle}
              onChange={(e) => setNewTitle(e.target.value)}
            />
            <Select
              aria-label="Task priority"
              value={newPriority}
              onChange={(e) =>
                setNewPriority(e.target.value as "low" | "medium" | "high" | "urgent")
              }
            >
              <option value="low">Low priority</option>
              <option value="medium">Medium priority</option>
              <option value="high">High priority</option>
              <option value="urgent">Urgent</option>
            </Select>
            <Select
              aria-label="Task category"
              value={newCategory}
              onChange={(e) => setNewCategory(e.target.value)}
            >
              <option value="prep">Prep</option>
              <option value="application">Application</option>
              <option value="coding">Coding</option>
              <option value="learning">Learning</option>
              <option value="team">Team</option>
              <option value="general">General</option>
            </Select>
            <Input
              type="date"
              aria-label="Task due date"
              value={newDue}
              onChange={(e) => setNewDue(e.target.value)}
            />
            <div className="flex gap-2">
              <Input
                type="number"
                min={5}
                max={1200}
                aria-label="Estimated minutes"
                value={newMins}
                onChange={(e) => setNewMins(e.target.value)}
                className="w-20"
              />
              <Button type="submit" className="flex-1">
                <Plus className="h-4 w-4" /> Add
              </Button>
            </div>
          </form>
        </CardContent>
      </Card>

      {/* Filters */}
      <div className="flex flex-wrap gap-3 items-center">
        <Select
          aria-label="Filter tasks by status"
          value={statusFilter}
          onChange={(e) => setStatusFilter(e.target.value)}
          className="w-40"
        >
          <option value="all">All statuses</option>
          <option value="todo">To do</option>
          <option value="in_progress">In progress</option>
          <option value="done">Completed</option>
        </Select>
        <Select
          aria-label="Filter tasks by priority"
          value={priorityFilter}
          onChange={(e) => setPriorityFilter(e.target.value)}
          className="w-40"
        >
          <option value="all">All priorities</option>
          <option value="urgent">Urgent</option>
          <option value="high">High</option>
          <option value="medium">Medium</option>
          <option value="low">Low</option>
        </Select>
        <Select
          aria-label="Sort tasks"
          value={sort}
          onChange={(e) => setSort(e.target.value)}
          className="w-44"
        >
          <option value="due_at">Sort: Due date</option>
          <option value="priority">Sort: Priority</option>
        </Select>
      </div>

      {loading ? (
        <CardListSkeleton count={3} />
      ) : tasks.length === 0 ? (
        <EmptyState
          icon={CheckSquare}
          title="No tasks found"
          description="Add your first preparation task above or use 'Prepare for this' on any opportunity."
        />
      ) : (
        <div className="space-y-3">
          {tasks.map((task) => (
            <Card key={task.id}>
              <CardContent className="p-4 space-y-3">
                <div className="flex items-start justify-between gap-3">
                  <div className="flex items-start gap-3 min-w-0">
                    <button
                      type="button"
                      onClick={() => handleToggleDone(task)}
                      aria-label={
                        task.status === "done" ? "Mark incomplete" : "Mark complete"
                      }
                      className="mt-0.5 text-[var(--brand-primary)] cursor-pointer"
                    >
                      {task.status === "done" ? (
                        <CheckCircle2 className="h-5 w-5 text-[var(--positive)]" />
                      ) : (
                        <Circle className="h-5 w-5 text-slate-400" />
                      )}
                    </button>
                    <div className="min-w-0">
                      <p
                        className={`text-sm font-semibold ${
                          task.status === "done"
                            ? "line-through text-[var(--ink-muted)]"
                            : "text-[var(--ink-primary)]"
                        }`}
                      >
                        {task.title}
                      </p>
                      <div className="flex flex-wrap items-center gap-2 mt-1">
                        <Badge
                          variant={
                            task.priority === "urgent" || task.priority === "high"
                              ? "warning"
                              : "neutral"
                          }
                        >
                          {task.priority}
                        </Badge>
                        <Badge variant="default">{task.category}</Badge>
                        {task.due_at && (
                          <span className="text-xs text-[var(--ink-muted)]">
                            Due:{" "}
                            {formatDateDisplay(task.due_at, {
                              isDateOnly: task.is_date_only,
                            })}
                          </span>
                        )}
                        {task.estimated_minutes && (
                          <span className="text-xs text-[var(--ink-muted)]">
                            ~{task.estimated_minutes}m
                          </span>
                        )}
                      </div>
                    </div>
                  </div>
                  <Button
                    variant="ghost"
                    size="icon"
                    onClick={() => handleDeleteTask(task.id)}
                    aria-label="Delete task"
                  >
                    <Trash2 className="h-4 w-4 text-slate-500" />
                  </Button>
                </div>

                {/* Subtasks */}
                <div className="pl-8 space-y-1.5">
                  {task.subtasks.map((sub) => (
                    <label
                      key={sub.id}
                      className="flex items-center gap-2 text-xs text-[var(--ink-secondary)] cursor-pointer"
                    >
                      <input
                        type="checkbox"
                        checked={sub.is_completed}
                        onChange={() => handleToggleSubtask(task.id, sub.id)}
                      />
                      <span className={sub.is_completed ? "line-through text-slate-400" : ""}>
                        {sub.title}
                      </span>
                    </label>
                  ))}
                  <div className="flex gap-2 pt-1 max-w-sm">
                    <Input
                      className="h-7 text-xs"
                      placeholder="Add subtask..."
                      value={subtaskDrafts[task.id] || ""}
                      onChange={(e) =>
                        setSubtaskDrafts((prev) => ({
                          ...prev,
                          [task.id]: e.target.value,
                        }))
                      }
                    />
                    <Button
                      size="sm"
                      variant="outline"
                      className="h-7 px-2 text-xs"
                      onClick={() => handleAddSubtask(task.id)}
                    >
                      Add
                    </Button>
                  </div>
                </div>
              </CardContent>
            </Card>
          ))}
        </div>
      )}
    </div>
  );
}
