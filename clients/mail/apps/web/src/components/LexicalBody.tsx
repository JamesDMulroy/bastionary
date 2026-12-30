"use client";

import { LexicalComposer } from "@lexical/react/LexicalComposer";
import { useLexicalComposerContext } from "@lexical/react/LexicalComposerContext";
import { ContentEditable } from "@lexical/react/LexicalContentEditable";
import { LexicalErrorBoundary } from "@lexical/react/LexicalErrorBoundary";
import { HistoryPlugin } from "@lexical/react/LexicalHistoryPlugin";
import { OnChangePlugin } from "@lexical/react/LexicalOnChangePlugin";
import { RichTextPlugin } from "@lexical/react/LexicalRichTextPlugin";
import {
  $createParagraphNode,
  $createTextNode,
  $getRoot,
  type EditorState,
} from "lexical";
import { useEffect, useRef } from "react";

export interface LexicalBodyProps {
  initialText: string;
  onChange: (plainText: string) => void;
}

const initialConfig = {
  namespace: "bm-composer",
  theme: {},
  onError: (error: Error) => {
    throw error;
  },
};

function rootToText(): string {
  return $getRoot()
    .getChildren()
    .map((child) => child.getTextContent())
    .join("\n");
}

function seedRoot(text: string): void {
  const root = $getRoot();
  root.clear();
  const lines = text.length > 0 ? text.split("\n") : [""];
  for (const line of lines) {
    const paragraph = $createParagraphNode();
    if (line.length > 0) {
      paragraph.append($createTextNode(line));
    }
    root.append(paragraph);
  }
}

function InitialTextPlugin({ text }: { text: string }) {
  const [editor] = useLexicalComposerContext();
  const lastSeeded = useRef<string | null>(null);

  useEffect(() => {
    if (lastSeeded.current === text) {
      return;
    }
    let current = "";
    editor.getEditorState().read(() => {
      current = rootToText();
    });
    if (lastSeeded.current !== null && current !== lastSeeded.current) {
      return;
    }
    lastSeeded.current = text;
    editor.update(() => {
      seedRoot(text);
    });
  }, [editor, text]);

  return null;
}

export function LexicalBody({ initialText, onChange }: LexicalBodyProps) {
  function handleChange(editorState: EditorState): void {
    editorState.read(() => {
      onChange(rootToText());
    });
  }

  return (
    <LexicalComposer initialConfig={initialConfig}>
      <div className="relative h-full w-full overflow-hidden rounded-2xl border border-[var(--bm-border)] bg-[rgba(143,210,255,0.04)] focus-within:border-[var(--bm-border-strong)]">
        <RichTextPlugin
          contentEditable={
            <ContentEditable
              aria-label="Message body"
              className="lexical-editor h-full w-full resize-none overflow-auto p-4 text-sm text-[var(--bm-fg)] outline-none"
            />
          }
          placeholder={
            <div className="pointer-events-none absolute left-4 top-4 text-sm text-[var(--bm-fg-muted)]">
              Write a message...
            </div>
          }
          ErrorBoundary={LexicalErrorBoundary}
        />
        <HistoryPlugin />
        <OnChangePlugin ignoreSelectionChange onChange={handleChange} />
        <InitialTextPlugin text={initialText} />
      </div>
    </LexicalComposer>
  );
}
