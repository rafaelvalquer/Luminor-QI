import * as React from 'react'

export function Table({
  className,
  ...props
}: React.HTMLAttributes<HTMLTableElement>) {
  return (
    <table
      className={[
        'w-full text-sm border-collapse',
        'caption-|-px-4 py-2 text-left font-medium text-muted-foreground',
        className,
      ].join(' ')}
      {...props}
    />
  )
}

Table.displayName = 'Table'

export function TableBody({
  className,
  ...props
}: React.HTMLAttributes<HTMLTableSectionElement>) {
  return <tbody className={[`bg-background`, className].join(' ')} {...props} />
}

TableBody.displayName = 'TableBody'

export function TableCell({
  className,
  ...props
}: React.HTMLAttributes<HTMLTableCellElement>) {
  return (
    <td className={[`p-4 align-middle border-t border-border/50`, className].join(' ')} {...props} />
  )
}

TableCell.displayName = 'TableCell'

export function TableHead({
  className,
  ...props
}: React.HTMLAttributes<HTMLTableCellElement>) {
  return (
    <th className={[`p-4 align-middle border-t border-border/50 text-left font-medium text-muted-foreground`, className].join(' ')} {...props} />
  )
}

TableHead.displayName = 'TableHead'

export function TableHeader({
  className,
  ...props
}: React.HTMLAttributes<HTMLTableSectionElement>) {
  return <thead className={[`text-xs uppercase`, className].join(' ')} {...props} />
}

TableHeader.displayName = 'TableHeader'

export function TableRow({
  className,
  ...props
}: React.HTMLAttributes<HTMLTableRowElement>) {
  return (
    <tr className={[`border-t border-border/50`, className].join(' ')} {...props} />
  )
}

TableRow.displayName = 'TableRow'
