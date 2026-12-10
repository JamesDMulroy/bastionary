# Feature Pitch: Bastionary

## Problem
Bastionary is a tool for creating and managing personal knowledge graphs. However, the current implementation lacks a feature to create and manage templates for recurring notes. This results in duplicated effort and inconsistencies when creating multiple notes with similar information.

## Appetite
As a power user of Bastionary, I want to be able to create and manage templates for common note types, so that I can easily and consistently create new notes with standardized information.

## Solution Sketch
We will implement a template management system that allows users to create, edit, and delete templates for various note types. These templates will serve as blueprints for creating new notes, ensuring that all notes have the same structure and content. 

### Rabbit Hole
- How do we handle conflicts when a template is edited, and a note is based on that template?
  We will implement a version control system, where each template has a version number. When a template is edited, the new version will be saved, and all notes based on that template will reference the new version number. This way, if there is a conflict, the user will be able to access the older version of the template that the note is based on.
- How will we handle permission control for template creation and editing?
  We will implement role-based permissions, where users can be granted permission to create, edit, and delete templates, depending on their role in the organization.

### No-go
- We will not implement a feature to automatically generate notes from templates, as this would require a deep understanding of the user's intent and context.
  This feature would require significant natural language processing and AI development, which is beyond the current scope of the project.
- We will not store templates in a way that would allow users to save them with custom tags or categories. 
  This would lead to more complexity and potential conflicts in the template management system.
