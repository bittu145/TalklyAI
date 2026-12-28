'use client';

import {
  Children,
  Fragment,
  isValidElement,
  useCallback,
  useEffect,
  useId,
  useMemo,
  useRef,
  useState,
  type ChangeEvent,
  type KeyboardEvent,
  type ReactElement,
  type ReactNode,
  type SelectHTMLAttributes,
} from 'react';
import { createPortal } from 'react-dom';
import { Check, ChevronDown } from 'lucide-react';

interface ParsedOption {
  value: string;
  label: ReactNode;
  textLabel: string;
  disabled?: boolean;
  group?: string;
}

function nodeToText(node: ReactNode): string {
  if (node === null || node === undefined || typeof node === 'boolean') return '';
  if (typeof node === 'string' || typeof node === 'number') return String(node);
  if (Array.isArray(node)) return node.map(nodeToText).join('');
  if (isValidElement<{ children?: ReactNode }>(node)) {
    return nodeToText(node.props.children);
  }
  return '';
}

function parseOptions(children: ReactNode, group?: string): ParsedOption[] {
  const result: ParsedOption[] = [];
  Children.forEach(children, (child) => {
    if (!isValidElement(child)) return;
    if (child.type === Fragment) {
      result.push(
        ...parseOptions((child.props as { children?: ReactNode }).children, group),
      );
      return;
    }
    if (child.type === 'optgroup') {
      const optGroupProps = child.props as { label?: string; children?: ReactNode };
      result.push(...parseOptions(optGroupProps.children, optGroupProps.label));
      return;
    }
    if (child.type === 'option') {
      const opt = child as ReactElement<{
        value?: string | number | readonly string[];
        children?: ReactNode;
        disabled?: boolean;
      }>;
      const label = opt.props.children;
      const textLabel = nodeToText(label);
      const rawValue = opt.props.value;
      const value = rawValue !== undefined ? String(rawValue) : textLabel;
      result.push({
        value,
        label: label ?? value,
        textLabel: textLabel || value,
        disabled: Boolean(opt.props.disabled),
        group,
      });
    }
  });
  return result;
}

export interface SelectProps
  extends Omit<SelectHTMLAttributes<HTMLSelectElement>, 'children'> {
  children?: ReactNode;
  leadIcon?: ReactNode;
  menuClassName?: string;
  placeholder?: string;
  wrapperClassName?: string;
}

/**
 * Modern accessible dropdown menu with the same `<Select><option /></Select>`
 * API as a native `<select>`.
 */
export function Select({
  className = '',
  wrapperClassName = '',
  menuClassName = '',
  children,
  value,
  defaultValue,
  onChange,
  disabled = false,
  id,
  name,
  required,
  leadIcon,
  placeholder,
  'aria-label': ariaLabel,
  'aria-labelledby': ariaLabelledBy,
  'aria-invalid': ariaInvalid,
  'aria-describedby': ariaDescribedBy,
  ...rest
}: SelectProps) {
  const generatedId = useId();
  const triggerId = id || generatedId;
  const listboxId = `${triggerId}-listbox`;

  const options = useMemo(() => parseOptions(children), [children]);

  const isControlled = value !== undefined;
  const [internalValue, setInternalValue] = useState<string>(() => {
    if (defaultValue !== undefined) return String(defaultValue);
    return options[0]?.value ?? '';
  });

  const currentValue = isControlled ? String(value ?? '') : internalValue;
  const selectedIndex = options.findIndex((o) => o.value === currentValue);
  const selectedOption = selectedIndex >= 0 ? options[selectedIndex] : undefined;

  const [open, setOpen] = useState(false);
  const [highlightedIndex, setHighlightedIndex] = useState<number>(-1);
  const [coords, setCoords] = useState<{
    top: number;
    left: number;
    width: number;
    maxHeight: number;
    placeAbove: boolean;
  } | null>(null);
  const [mounted, setMounted] = useState(false);

  const triggerRef = useRef<HTMLButtonElement>(null);
  const menuRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    setMounted(true);
  }, []);

  const updatePosition = useCallback(() => {
    const el = triggerRef.current;
    if (!el) return;
    const rect = el.getBoundingClientRect();
    const gap = 6;
    const viewportMargin = 10;
    const spaceBelow = window.innerHeight - rect.bottom - gap - viewportMargin;
    const spaceAbove = rect.top - gap - viewportMargin;
    const preferredMax = 280;
    const placeAbove = spaceBelow < 180 && spaceAbove > spaceBelow;
    const maxHeight = Math.max(
      120,
      Math.min(preferredMax, placeAbove ? spaceAbove : spaceBelow),
    );
    const width = Math.max(rect.width, 168);
    let left = rect.left;
    if (left + width > window.innerWidth - viewportMargin) {
      left = Math.max(viewportMargin, window.innerWidth - width - viewportMargin);
    }
    setCoords({
      top: placeAbove ? rect.top - gap : rect.bottom + gap,
      left,
      width,
      maxHeight,
      placeAbove,
    });
  }, []);

  const openMenu = useCallback(() => {
    if (disabled || options.length === 0) return;
    updatePosition();
    setHighlightedIndex(selectedIndex >= 0 ? selectedIndex : 0);
    setOpen(true);
  }, [disabled, options.length, selectedIndex, updatePosition]);

  const closeMenu = useCallback((returnFocus = false) => {
    setOpen(false);
    if (returnFocus) triggerRef.current?.focus();
  }, []);

  const selectValue = useCallback(
    (opt: ParsedOption) => {
      if (opt.disabled) return;
      if (!isControlled) setInternalValue(opt.value);
      if (onChange) {
        const syntheticTarget = {
          value: opt.value,
          name: name ?? '',
          id: triggerId,
        } as unknown as EventTarget & HTMLSelectElement;
        const syntheticEvent = {
          target: syntheticTarget,
          currentTarget: syntheticTarget,
          nativeEvent: new Event('change'),
          bubbles: true,
          cancelable: true,
          preventDefault() {},
          stopPropagation() {},
          persist() {},
        } as unknown as ChangeEvent<HTMLSelectElement>;
        onChange(syntheticEvent);
      }
      closeMenu(true);
    },
    [closeMenu, isControlled, name, onChange, triggerId],
  );

  // Close on outside click, escape, resize, or scroll outside the menu
  useEffect(() => {
    if (!open) return;
    updatePosition();

    const onPointerDown = (e: MouseEvent) => {
      const target = e.target as Node;
      if (
        triggerRef.current?.contains(target) ||
        menuRef.current?.contains(target)
      ) {
        return;
      }
      closeMenu(false);
    };

    const onScroll = (e: Event) => {
      if (menuRef.current && e.target instanceof Node && menuRef.current.contains(e.target)) {
        return;
      }
      updatePosition();
    };

    const onResize = () => updatePosition();

    document.addEventListener('mousedown', onPointerDown);
    window.addEventListener('scroll', onScroll, true);
    window.addEventListener('resize', onResize);
    return () => {
      document.removeEventListener('mousedown', onPointerDown);
      window.removeEventListener('scroll', onScroll, true);
      window.removeEventListener('resize', onResize);
    };
  }, [open, closeMenu, updatePosition]);

  // Keep highlighted option scrolled into view
  useEffect(() => {
    if (!open || highlightedIndex < 0) return;
    const item = menuRef.current?.querySelector<HTMLElement>(
      `[data-option-index="${highlightedIndex}"]`,
    );
    item?.scrollIntoView({ block: 'nearest' });
  }, [open, highlightedIndex]);

  const moveHighlight = (dir: 1 | -1) => {
    if (options.length === 0) return;
    let next = highlightedIndex;
    for (let i = 0; i < options.length; i++) {
      next = (next + dir + options.length) % options.length;
      if (!options[next].disabled) {
        setHighlightedIndex(next);
        return;
      }
    }
  };

  const handleKeyDown = (e: KeyboardEvent<HTMLButtonElement>) => {
    if (disabled) return;
    if (e.key === 'ArrowDown') {
      e.preventDefault();
      if (!open) openMenu();
      else moveHighlight(1);
    } else if (e.key === 'ArrowUp') {
      e.preventDefault();
      if (!open) openMenu();
      else moveHighlight(-1);
    } else if (e.key === 'Home' && open) {
      e.preventDefault();
      const first = options.findIndex((o) => !o.disabled);
      if (first >= 0) setHighlightedIndex(first);
    } else if (e.key === 'End' && open) {
      e.preventDefault();
      for (let i = options.length - 1; i >= 0; i--) {
        if (!options[i].disabled) {
          setHighlightedIndex(i);
          break;
        }
      }
    } else if (e.key === 'Enter' || e.key === ' ') {
      e.preventDefault();
      if (!open) openMenu();
      else if (highlightedIndex >= 0 && options[highlightedIndex]) {
        selectValue(options[highlightedIndex]);
      }
    } else if (e.key === 'Escape' && open) {
      e.preventDefault();
      e.stopPropagation();
      closeMenu(true);
    } else if (e.key === 'Tab' && open) {
      closeMenu(false);
    }
  };

  // Preserve `data-autofocus` and other harmless props passed to trigger
  const autoFocusData = (rest as Record<string, unknown>)['data-autofocus'];

  return (
    <div className={`relative ${wrapperClassName}`}>
      {name ? (
        <input type="hidden" name={name} value={currentValue} required={required} />
      ) : null}
      <button
        ref={triggerRef}
        id={triggerId}
        type="button"
        role="combobox"
        aria-haspopup="listbox"
        aria-expanded={open}
        aria-controls={open ? listboxId : undefined}
        aria-label={ariaLabel}
        aria-labelledby={ariaLabelledBy}
        aria-invalid={ariaInvalid}
        aria-describedby={ariaDescribedBy}
        data-autofocus={autoFocusData as string | undefined}
        disabled={disabled}
        onClick={() => (open ? closeMenu(false) : openMenu())}
        onKeyDown={handleKeyDown}
        className={`flex h-9 w-full items-center justify-between gap-2 rounded-lg border bg-white px-3 text-left text-[13px] font-medium text-neutral-900 shadow-[0_1px_2px_rgba(0,0,0,0.04)] outline-none transition-all duration-150 ${
          open
            ? 'border-neutral-900 ring-2 ring-neutral-900/10'
            : 'border-neutral-200 hover:border-neutral-300 hover:bg-neutral-50/70'
        } focus-visible:border-neutral-900 focus-visible:ring-2 focus-visible:ring-neutral-900/10 disabled:cursor-not-allowed disabled:opacity-50 ${className}`}
      >
        <span className="flex min-w-0 items-center gap-2">
          {leadIcon && (
            <span className="flex shrink-0 items-center text-neutral-500">
              {leadIcon}
            </span>
          )}
          <span
            className={`truncate ${
              selectedOption ? 'text-neutral-900' : 'text-neutral-400'
            }`}
          >
            {selectedOption ? selectedOption.label : placeholder ?? 'Select…'}
          </span>
        </span>
        <ChevronDown
          size={15}
          strokeWidth={1.9}
          className={`shrink-0 text-neutral-400 transition-transform duration-200 ${
            open ? 'rotate-180 text-neutral-700' : ''
          }`}
          aria-hidden="true"
        />
      </button>

      {mounted &&
        open &&
        coords &&
        createPortal(
          <div
            ref={menuRef}
            id={listboxId}
            role="listbox"
            aria-label={ariaLabel}
            style={{
              position: 'fixed',
              top: coords.top,
              left: coords.left,
              minWidth: coords.width,
              maxWidth: 'min(360px, calc(100vw - 20px))',
              maxHeight: coords.maxHeight,
              transform: coords.placeAbove ? 'translateY(-100%)' : undefined,
            }}
            className={`ds-scroll z-[100] overflow-y-auto rounded-xl border border-neutral-200/90 bg-white/95 p-1.5 backdrop-blur-md shadow-[0_14px_34px_-10px_rgba(0,0,0,0.16),0_2px_8px_-2px_rgba(0,0,0,0.06)] animate-in fade-in-0 zoom-in-95 duration-150 ${menuClassName}`}
          >
            {options.map((opt, idx) => {
              const isSelected = opt.value === currentValue;
              const isHighlighted = idx === highlightedIndex;
              const showGroup =
                opt.group && (idx === 0 || options[idx - 1].group !== opt.group);

              return (
                <Fragment key={`${opt.value}-${idx}`}>
                  {showGroup && (
                    <div className="px-2.5 pb-1 pt-2 text-[11px] font-semibold uppercase tracking-wider text-neutral-400 first:pt-1">
                      {opt.group}
                    </div>
                  )}
                  <div
                    role="option"
                    data-option-index={idx}
                    aria-selected={isSelected}
                    aria-disabled={opt.disabled || undefined}
                    onMouseEnter={() => {
                      if (!opt.disabled) setHighlightedIndex(idx);
                    }}
                    onMouseDown={(e) => {
                      // Prevent trigger blur before click registers
                      e.preventDefault();
                    }}
                    onClick={() => selectValue(opt)}
                    className={`flex cursor-pointer items-center justify-between gap-3 rounded-lg px-2.5 py-2 text-[13.5px] leading-snug transition-colors duration-100 ${
                      opt.disabled
                        ? 'cursor-not-allowed text-neutral-300'
                        : isSelected
                          ? 'bg-neutral-100 font-semibold text-neutral-950'
                          : isHighlighted
                            ? 'bg-neutral-100/80 text-neutral-950'
                            : 'text-neutral-700 hover:bg-neutral-100/80 hover:text-neutral-950'
                    }`}
                  >
                    <span className="min-w-0 flex-1 truncate">{opt.label}</span>
                    {isSelected && (
                      <Check
                        size={15}
                        strokeWidth={2.25}
                        className="shrink-0 text-neutral-900"
                        aria-hidden="true"
                      />
                    )}
                  </div>
                </Fragment>
              );
            })}
          </div>,
          document.body,
        )}
    </div>
  );
}
